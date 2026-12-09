from datetime import UTC, datetime
from uuid import UUID

from geoalchemy2.elements import WKTElement
from sqlalchemy import create_engine, delete, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from aplicacion.dominio.enumeraciones import EstadoEscenario, TipoPerfilPlantilla
from aplicacion.esquemas.auditoria_as_is import ResultadoAuditoriaAsIs
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.impacto_exportacion import RegistroAuditoria
from aplicacion.esquemas.optimizacion import PlanRuta
from aplicacion.esquemas.plantillas import (
    ExcepcionPlantilla,
    PlantillaEstandar,
    ReglasBlandas,
)
from aplicacion.esquemas.reglas_ia import ReglaParseada, RespuestaExplicarRutas
from aplicacion.repositorios.interfaz import (
    FilaErrorDemanda,
    PasajeroAnonimizado,
    RegistroComputoOptimizacion,
    RepositorioTraxCopilot,
)
from aplicacion.repositorios.modelos_orm import (
    BaseOrm,
    TablaAuditoriaAsIs,
    TablaBitacoraAuditoria,
    TablaComputoOptimizacion,
    TablaErrorDemanda,
    TablaEscenario,
    TablaExcepcionPlantilla,
    TablaExplicacionRuta,
    TablaPasajeroAnonimizado,
    TablaPlantillaEstandar,
    TablaReglaEscenario,
    TablaRutaOptimizada,
)
from aplicacion.repositorios.plantillas_iniciales import construir_plantillas_oficiales


def _punto_wkt(latitud: float, longitud: float) -> WKTElement:
    return WKTElement(f"POINT({longitud} {latitud})", srid=4326)


class RepositorioPostgis(RepositorioTraxCopilot):
    def __init__(self, url_base_datos: str) -> None:
        self._motor = create_engine(url_base_datos, pool_pre_ping=True, future=True)
        self._fabrica_sesion = sessionmaker(
            bind=self._motor,
            expire_on_commit=False,
            class_=Session,
        )

    def verificar_salud_bd(self) -> bool:
        try:
            with self._motor.connect() as conexion:
                conexion.execute(text("SELECT PostGIS_Version()"))
            return True
        except SQLAlchemyError:
            return False

    def inicializar_esquema_y_semillas(self) -> None:
        with self._motor.begin() as conexion:
            conexion.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        BaseOrm.metadata.create_all(bind=self._motor)
        with self._fabrica_sesion() as sesion:
            existentes = sesion.scalar(select(func.count(TablaPlantillaEstandar.plantilla_id)))
            if existentes and existentes > 0:
                return
            for plantilla in construir_plantillas_oficiales():
                sesion.add(self._plantilla_a_orm(plantilla))
            sesion.commit()

    def _plantilla_a_orm(self, plantilla: PlantillaEstandar) -> TablaPlantillaEstandar:
        return TablaPlantillaEstandar(
            plantilla_id=plantilla.plantilla_id,
            tipo_perfil=plantilla.tipo_perfil.value,
            version=plantilla.version,
            activa=plantilla.activa,
            datos_json=plantilla.model_dump(mode="json", by_alias=True),
            actualizada_en=plantilla.actualizada_en,
        )

    def crear_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        registro = TablaEscenario(
            escenario_id=escenario.escenario_id,
            nombre=escenario.nombre,
            nombre_cliente=escenario.nombre_cliente,
            region=escenario.region,
            estado=escenario.estado.value,
            plantilla_id=escenario.plantilla_id,
            version_plantilla=escenario.version_plantilla,
            total_pasajeros=escenario.total_pasajeros,
            nombre_destino=escenario.nombre_destino,
            geometria_destino=_punto_wkt(
                escenario.ubicacion_destino.latitud,
                escenario.ubicacion_destino.longitud,
            ),
            datos_json=escenario.model_dump(mode="json", by_alias=True),
            cumple_nom087=escenario.cumple_nom087,
            creado_por=escenario.creado_por,
            creado_en=escenario.creado_en,
            actualizado_en=escenario.actualizado_en,
        )
        with self._fabrica_sesion() as sesion:
            sesion.add(registro)
            sesion.commit()
        return escenario

    def obtener_escenario(self, escenario_id: UUID) -> EscenarioRespuesta | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaEscenario, escenario_id)
            if fila is None:
                return None
            return EscenarioRespuesta.model_validate(fila.datos_json)

    def listar_escenarios(
        self,
        estado: EstadoEscenario | None = None,
        region: str | None = None,
        limite: int = 20,
        desplazamiento: int = 0,
    ) -> tuple[int, list[EscenarioRespuesta]]:
        with self._fabrica_sesion() as sesion:
            consulta = select(TablaEscenario)
            if estado is not None:
                consulta = consulta.where(TablaEscenario.estado == estado.value)
            if region:
                consulta = consulta.where(func.lower(TablaEscenario.region) == region.lower())
            total = sesion.scalar(select(func.count()).select_from(consulta.subquery())) or 0
            filas = sesion.scalars(
                consulta.order_by(TablaEscenario.creado_en.desc())
                .offset(desplazamiento)
                .limit(limite),
            ).all()
            elementos = [EscenarioRespuesta.model_validate(fila.datos_json) for fila in filas]
            return (int(total), elementos)

    def actualizar_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaEscenario, escenario.escenario_id)
            if fila is None:
                return self.crear_escenario(escenario)
            fila.estado = escenario.estado.value
            fila.plantilla_id = escenario.plantilla_id
            fila.version_plantilla = escenario.version_plantilla
            fila.total_pasajeros = escenario.total_pasajeros
            fila.cumple_nom087 = escenario.cumple_nom087
            fila.actualizado_en = escenario.actualizado_en
            fila.datos_json = escenario.model_dump(mode="json", by_alias=True)
            sesion.commit()
        return escenario

    def guardar_demanda_anonimizada(
        self,
        escenario_id: UUID,
        pasajeros: list[PasajeroAnonimizado],
        errores: list[FilaErrorDemanda],
    ) -> None:
        with self._fabrica_sesion() as sesion:
            sesion.execute(
                delete(TablaPasajeroAnonimizado).where(
                    TablaPasajeroAnonimizado.escenario_id == escenario_id,
                ),
            )
            sesion.execute(
                delete(TablaErrorDemanda).where(TablaErrorDemanda.escenario_id == escenario_id),
            )
            registros_pax = [
                TablaPasajeroAnonimizado(
                    escenario_id=escenario_id,
                    token_pasajero=pax.token_pasajero,
                    turno_id=pax.turno_id,
                    latitud_nodo=pax.latitud_nodo,
                    longitud_nodo=pax.longitud_nodo,
                    geometria_nodo=_punto_wkt(pax.latitud_nodo, pax.longitud_nodo),
                )
                for pax in pasajeros
            ]
            registros_error = [
                TablaErrorDemanda(
                    escenario_id=escenario_id,
                    numero_fila=err.numero_fila,
                    motivo=err.motivo,
                    contenido_sanitizado=err.contenido_sanitizado,
                )
                for err in errores
            ]
            sesion.add_all(registros_pax)
            sesion.add_all(registros_error)
            sesion.commit()

    def obtener_pasajeros_escenario(self, escenario_id: UUID) -> list[PasajeroAnonimizado]:
        with self._fabrica_sesion() as sesion:
            filas = sesion.scalars(
                select(TablaPasajeroAnonimizado).where(
                    TablaPasajeroAnonimizado.escenario_id == escenario_id,
                ),
            ).all()
            return [
                PasajeroAnonimizado(
                    token_pasajero=fila.token_pasajero,
                    escenario_id=fila.escenario_id,
                    turno_id=fila.turno_id,
                    latitud_nodo=fila.latitud_nodo,
                    longitud_nodo=fila.longitud_nodo,
                )
                for fila in filas
            ]

    def obtener_errores_demanda(self, escenario_id: UUID) -> list[FilaErrorDemanda]:
        with self._fabrica_sesion() as sesion:
            filas = sesion.scalars(
                select(TablaErrorDemanda)
                .where(TablaErrorDemanda.escenario_id == escenario_id)
                .order_by(TablaErrorDemanda.numero_fila.asc()),
            ).all()
            return [
                FilaErrorDemanda(
                    numero_fila=fila.numero_fila,
                    motivo=fila.motivo,
                    contenido_sanitizado=fila.contenido_sanitizado,
                )
                for fila in filas
            ]

    def listar_plantillas(
        self,
        tipo_perfil: TipoPerfilPlantilla | None = None,
    ) -> list[PlantillaEstandar]:
        with self._fabrica_sesion() as sesion:
            consulta = select(TablaPlantillaEstandar)
            if tipo_perfil is not None:
                consulta = consulta.where(TablaPlantillaEstandar.tipo_perfil == tipo_perfil.value)
            filas = sesion.scalars(consulta.order_by(TablaPlantillaEstandar.plantilla_id)).all()
            return [PlantillaEstandar.model_validate(fila.datos_json) for fila in filas]

    def obtener_plantilla(self, plantilla_id: str) -> PlantillaEstandar | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaPlantillaEstandar, plantilla_id)
            if fila is None:
                return None
            return PlantillaEstandar.model_validate(fila.datos_json)

    def guardar_plantilla(self, plantilla: PlantillaEstandar) -> PlantillaEstandar:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaPlantillaEstandar, plantilla.plantilla_id)
            if fila is None:
                sesion.add(self._plantilla_a_orm(plantilla))
            else:
                fila.tipo_perfil = plantilla.tipo_perfil.value
                fila.version = plantilla.version
                fila.activa = plantilla.activa
                fila.datos_json = plantilla.model_dump(mode="json", by_alias=True)
                fila.actualizada_en = plantilla.actualizada_en
            sesion.commit()
        return plantilla

    def guardar_reglas_blandas_escenario(
        self,
        escenario_id: UUID,
        reglas_blandas: ReglasBlandas,
        excepciones: list[ExcepcionPlantilla],
    ) -> None:
        with self._fabrica_sesion() as sesion:
            fila_esc = sesion.get(TablaEscenario, escenario_id)
            if fila_esc is not None:
                fila_esc.reglas_blandas_json = reglas_blandas.model_dump(
                    mode="json",
                    by_alias=True,
                )
            sesion.execute(
                delete(TablaExcepcionPlantilla).where(
                    TablaExcepcionPlantilla.escenario_id == escenario_id,
                ),
            )
            for excepcion in excepciones:
                sesion.add(
                    TablaExcepcionPlantilla(
                        excepcion_id=excepcion.excepcion_id,
                        escenario_id=escenario_id,
                        datos_json=excepcion.model_dump(mode="json", by_alias=True),
                    ),
                )
            sesion.commit()

    def obtener_reglas_blandas_escenario(self, escenario_id: UUID) -> ReglasBlandas | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaEscenario, escenario_id)
            if fila is None or fila.reglas_blandas_json is None:
                return None
            return ReglasBlandas.model_validate(fila.reglas_blandas_json)

    def listar_excepciones_escenario(self, escenario_id: UUID) -> list[ExcepcionPlantilla]:
        with self._fabrica_sesion() as sesion:
            filas = sesion.scalars(
                select(TablaExcepcionPlantilla).where(
                    TablaExcepcionPlantilla.escenario_id == escenario_id,
                ),
            ).all()
            return [ExcepcionPlantilla.model_validate(fila.datos_json) for fila in filas]

    def actualizar_excepcion_plantilla(
        self,
        escenario_id: UUID,
        excepcion: ExcepcionPlantilla,
    ) -> ExcepcionPlantilla | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaExcepcionPlantilla, excepcion.excepcion_id)
            if fila is None or fila.escenario_id != escenario_id:
                return None
            fila.datos_json = excepcion.model_dump(mode="json", by_alias=True)
            sesion.commit()
            return excepcion

    def guardar_auditoria_as_is(
        self,
        escenario_id: UUID,
        resultado: ResultadoAuditoriaAsIs,
    ) -> ResultadoAuditoriaAsIs:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaAuditoriaAsIs, escenario_id)
            datos = resultado.model_dump(mode="json", by_alias=True)
            if fila is None:
                sesion.add(TablaAuditoriaAsIs(escenario_id=escenario_id, datos_json=datos))
            else:
                fila.datos_json = datos
            sesion.commit()
        return resultado

    def obtener_auditoria_as_is(self, escenario_id: UUID) -> ResultadoAuditoriaAsIs | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaAuditoriaAsIs, escenario_id)
            if fila is None:
                return None
            return ResultadoAuditoriaAsIs.model_validate(fila.datos_json)

    def agregar_reglas_escenario(
        self,
        escenario_id: UUID,
        reglas: list[ReglaParseada],
    ) -> None:
        with self._fabrica_sesion() as sesion:
            for regla in reglas:
                sesion.merge(
                    TablaReglaEscenario(
                        regla_id=regla.regla_id,
                        escenario_id=escenario_id,
                        datos_json=regla.model_dump(mode="json", by_alias=True),
                    ),
                )
            sesion.commit()

    def listar_reglas_escenario(self, escenario_id: UUID) -> list[ReglaParseada]:
        with self._fabrica_sesion() as sesion:
            filas = sesion.scalars(
                select(TablaReglaEscenario).where(
                    TablaReglaEscenario.escenario_id == escenario_id,
                ),
            ).all()
            return [ReglaParseada.model_validate(fila.datos_json) for fila in filas]

    def actualizar_regla_escenario(
        self,
        escenario_id: UUID,
        regla: ReglaParseada,
    ) -> ReglaParseada | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.get(TablaReglaEscenario, regla.regla_id)
            if fila is None or fila.escenario_id != escenario_id:
                return None
            fila.datos_json = regla.model_dump(mode="json", by_alias=True)
            sesion.commit()
            return regla

    def guardar_rutas_escenario(
        self,
        escenario_id: UUID,
        rutas: list[PlanRuta],
        tiempo_computo_segundos: float,
    ) -> None:
        total_pasajeros = sum(ruta.pasajeros_asignados for ruta in rutas)
        with self._fabrica_sesion() as sesion:
            sesion.execute(
                delete(TablaRutaOptimizada).where(
                    TablaRutaOptimizada.escenario_id == escenario_id,
                ),
            )
            for ruta in rutas:
                sesion.add(
                    TablaRutaOptimizada(
                        escenario_id=escenario_id,
                        ruta_id=ruta.ruta_id,
                        turno_id=ruta.turno_id,
                        candidata_ev=ruta.candidata_ev,
                        datos_json=ruta.model_dump(mode="json", by_alias=True),
                    ),
                )
            sesion.add(
                TablaComputoOptimizacion(
                    escenario_id=escenario_id,
                    cantidad_pasajeros=total_pasajeros,
                    tiempo_computo_segundos=tiempo_computo_segundos,
                    marca_tiempo=datetime.now(UTC),
                ),
            )
            sesion.commit()

    def listar_rutas_escenario(
        self,
        escenario_id: UUID,
        turno_id: str | None = None,
        solo_candidatas_ev: bool | None = None,
    ) -> list[PlanRuta]:
        with self._fabrica_sesion() as sesion:
            consulta = select(TablaRutaOptimizada).where(
                TablaRutaOptimizada.escenario_id == escenario_id,
            )
            if turno_id:
                consulta = consulta.where(TablaRutaOptimizada.turno_id == turno_id)
            if solo_candidatas_ev:
                consulta = consulta.where(TablaRutaOptimizada.candidata_ev.is_(True))
            filas = sesion.scalars(consulta.order_by(TablaRutaOptimizada.ruta_id)).all()
            return [PlanRuta.model_validate(fila.datos_json) for fila in filas]

    def obtener_ruta(self, escenario_id: UUID, ruta_id: str) -> PlanRuta | None:
        with self._fabrica_sesion() as sesion:
            fila = sesion.scalar(
                select(TablaRutaOptimizada).where(
                    TablaRutaOptimizada.escenario_id == escenario_id,
                    TablaRutaOptimizada.ruta_id == ruta_id,
                ),
            )
            if fila is None:
                return None
            return PlanRuta.model_validate(fila.datos_json)

    def actualizar_ruta(self, escenario_id: UUID, ruta: PlanRuta) -> PlanRuta:
        with self._fabrica_sesion() as sesion:
            fila = sesion.scalar(
                select(TablaRutaOptimizada).where(
                    TablaRutaOptimizada.escenario_id == escenario_id,
                    TablaRutaOptimizada.ruta_id == ruta.ruta_id,
                ),
            )
            if fila is not None:
                fila.candidata_ev = ruta.candidata_ev
                fila.datos_json = ruta.model_dump(mode="json", by_alias=True)
                sesion.commit()
        return ruta

    def guardar_explicacion_rutas(
        self,
        escenario_id: UUID,
        explicacion: RespuestaExplicarRutas,
    ) -> None:
        with self._fabrica_sesion() as sesion:
            datos = explicacion.model_dump(mode="json", by_alias=True)
            fila = sesion.get(TablaExplicacionRuta, escenario_id)
            if fila is None:
                sesion.add(TablaExplicacionRuta(escenario_id=escenario_id, datos_json=datos))
            else:
                fila.datos_json = datos
            sesion.commit()

    def registrar_auditoria(self, registro: RegistroAuditoria) -> RegistroAuditoria:
        with self._fabrica_sesion() as sesion:
            sesion.add(
                TablaBitacoraAuditoria(
                    bitacora_id=registro.bitacora_id,
                    escenario_id=registro.escenario_id,
                    tipo_evento=registro.tipo_evento,
                    marca_tiempo=registro.marca_tiempo,
                    datos_json=registro.model_dump(mode="json", by_alias=True),
                ),
            )
            sesion.commit()
        return registro

    def listar_registros_auditoria(
        self,
        escenario_id: UUID | None = None,
        tipo_evento: str | None = None,
        limite: int = 50,
    ) -> list[RegistroAuditoria]:
        with self._fabrica_sesion() as sesion:
            consulta = select(TablaBitacoraAuditoria)
            if escenario_id is not None:
                consulta = consulta.where(TablaBitacoraAuditoria.escenario_id == escenario_id)
            if tipo_evento:
                consulta = consulta.where(TablaBitacoraAuditoria.tipo_evento == tipo_evento)
            filas = sesion.scalars(
                consulta.order_by(TablaBitacoraAuditoria.marca_tiempo.desc()).limit(limite),
            ).all()
            return [RegistroAuditoria.model_validate(fila.datos_json) for fila in filas]

    def obtener_registros_computo(self) -> list[RegistroComputoOptimizacion]:
        with self._fabrica_sesion() as sesion:
            filas = sesion.scalars(select(TablaComputoOptimizacion)).all()
            return [
                RegistroComputoOptimizacion(
                    escenario_id=fila.escenario_id,
                    cantidad_pasajeros=fila.cantidad_pasajeros,
                    tiempo_computo_segundos=fila.tiempo_computo_segundos,
                    marca_tiempo=fila.marca_tiempo,
                )
                for fila in filas
            ]
