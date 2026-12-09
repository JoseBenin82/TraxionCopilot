from datetime import UTC, datetime
from uuid import UUID, uuid4

from aplicacion.dominio.enumeraciones import (
    EstadoAsignacionPlantilla,
    EstadoExcepcionPlantilla,
    NivelAlertaExcepcion,
    TipoEventoAuditoria,
    TipoPerfilPlantilla,
)
from aplicacion.errores import ErrorNoEncontrado
from aplicacion.esquemas.plantillas import (
    ExcepcionPlantilla,
    PlantillaEstandar,
    ReglasBlandas,
    RespuestaAsignarPlantilla,
    SolicitudAprobarExcepcion,
    SolicitudAsignarPlantilla,
    SolicitudCrearPlantilla,
)
from aplicacion.repositorios.interfaz import RepositorioTraxCopilot
from aplicacion.seguridad.autenticacion import UsuarioAutenticado
from aplicacion.servicios.servicio_gobernanza import ServicioGobernanza

UMBRAL_RADIO_CAMINATA_CORPORATIVO_M = 800
UMBRAL_TIEMPO_BORDO_CORPORATIVO_MIN = 75
UMBRAL_HOLGURA_MINIMA_CORPORATIVA_MIN = 10


class ServicioPlantillas:
    def __init__(
        self,
        repositorio: RepositorioTraxCopilot,
        servicio_gobernanza: ServicioGobernanza,
    ) -> None:
        self._repositorio = repositorio
        self._servicio_gobernanza = servicio_gobernanza

    def listar_plantillas(
        self,
        tipo_perfil: TipoPerfilPlantilla | None = None,
    ) -> list[PlantillaEstandar]:
        return self._repositorio.listar_plantillas(tipo_perfil=tipo_perfil)

    def obtener_plantilla(self, plantilla_id: str) -> PlantillaEstandar:
        plantilla = self._repositorio.obtener_plantilla(plantilla_id)
        if plantilla is None:
            raise ErrorNoEncontrado(f"No se encontro la plantilla {plantilla_id}.")
        return plantilla

    def crear_plantilla(
        self,
        solicitud: SolicitudCrearPlantilla,
        usuario: UsuarioAutenticado,
    ) -> PlantillaEstandar:
        prefijo = solicitud.tipo_perfil.value[:4]
        plantilla_id = f"TPL-{prefijo}-{str(uuid4())[:6].upper()}"
        plantilla = PlantillaEstandar(
            plantilla_id=plantilla_id,
            nombre=solicitud.nombre,
            tipo_perfil=solicitud.tipo_perfil,
            modo_objetivo=solicitud.modo_objetivo,
            reglas_duras=solicitud.reglas_duras,
            reglas_blandas=solicitud.reglas_blandas,
            version="2026.2",
            activa=True,
            actualizada_en=datetime.now(UTC),
        )
        guardada = self._repositorio.guardar_plantilla(plantilla)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.PLANTILLA_ASIGNADA,
            version_plantilla=guardada.version,
            detalles={"plantilla_creada": guardada.plantilla_id},
        )
        return guardada

    def asignar_plantilla_a_escenario(
        self,
        escenario_id: UUID,
        solicitud: SolicitudAsignarPlantilla,
        usuario: UsuarioAutenticado,
    ) -> RespuestaAsignarPlantilla:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        plantilla = self.obtener_plantilla(solicitud.plantilla_id)
        reglas_efectivas = solicitud.sobrescritura_reglas_blandas or plantilla.reglas_blandas
        excepciones = self._detectar_excepciones_corporativas(plantilla, reglas_efectivas)
        self._repositorio.guardar_reglas_blandas_escenario(
            escenario_id=escenario_id,
            reglas_blandas=reglas_efectivas,
            excepciones=excepciones,
        )
        escenario_actualizado = escenario.model_copy(
            update={
                "plantilla_id": plantilla.plantilla_id,
                "version_plantilla": plantilla.version,
                "actualizado_en": datetime.now(UTC),
            },
        )
        self._repositorio.actualizar_escenario(escenario_actualizado)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.PLANTILLA_ASIGNADA,
            escenario_id=escenario_id,
            version_plantilla=plantilla.version,
            detalles={
                "plantilla_id": plantilla.plantilla_id,
                "cantidad_excepciones": len(excepciones),
                "justificacion": solicitud.justificacion_excepcion,
            },
        )
        estado = (
            EstadoAsignacionPlantilla.REQUIERE_AUTORIZACION_SUPERVISOR
            if excepciones
            else EstadoAsignacionPlantilla.APLICADA
        )
        return RespuestaAsignarPlantilla(
            escenario_id=escenario_id,
            plantilla_id=plantilla.plantilla_id,
            version_plantilla=plantilla.version,
            estado=estado,
            excepciones=excepciones,
        )

    def aprobar_excepcion(
        self,
        escenario_id: UUID,
        excepcion_id: str,
        solicitud: SolicitudAprobarExcepcion,
        usuario: UsuarioAutenticado,
    ) -> ExcepcionPlantilla:
        excepciones = self._repositorio.listar_excepciones_escenario(escenario_id)
        objetivo = next((item for item in excepciones if item.excepcion_id == excepcion_id), None)
        if objetivo is None:
            raise ErrorNoEncontrado(f"No se encontro la excepcion {excepcion_id}.")
        nuevo_estado = (
            EstadoExcepcionPlantilla.APROBADA
            if solicitud.aprobada
            else EstadoExcepcionPlantilla.RECHAZADA
        )
        actualizada = objetivo.model_copy(
            update={"estado": nuevo_estado, "aprobada_por": usuario.actor_id},
        )
        self._repositorio.actualizar_excepcion_plantilla(escenario_id, actualizada)
        self._servicio_gobernanza.registrar_evento(
            usuario=usuario,
            tipo_evento=TipoEventoAuditoria.EXCEPCION_APROBADA,
            escenario_id=escenario_id,
            detalles={
                "excepcion_id": excepcion_id,
                "estado": nuevo_estado.value,
                "justificacion": solicitud.justificacion,
            },
        )
        return actualizada

    def obtener_plantilla_y_reglas_efectivas(
        self,
        escenario_id: UUID,
    ) -> tuple[PlantillaEstandar, ReglasBlandas]:
        escenario = self._repositorio.obtener_escenario(escenario_id)
        if escenario is None:
            raise ErrorNoEncontrado(f"No se encontro el escenario {escenario_id}.")
        plantilla_id = escenario.plantilla_id or "TPL-IND-01"
        plantilla = self.obtener_plantilla(plantilla_id)
        reglas_blandas = (
            self._repositorio.obtener_reglas_blandas_escenario(escenario_id)
            or plantilla.reglas_blandas
        )
        return (plantilla, reglas_blandas)

    def _detectar_excepciones_corporativas(
        self,
        plantilla: PlantillaEstandar,
        reglas: ReglasBlandas,
    ) -> list[ExcepcionPlantilla]:
        excepciones: list[ExcepcionPlantilla] = []
        umbral_ocupacion = plantilla.reglas_blandas.ocupacion_minima_sin_justificacion_pct
        if reglas.ocupacion_objetivo_pct < umbral_ocupacion:
            excepciones.append(
                self._crear_excepcion(
                    "target_occupancy_pct",
                    umbral_ocupacion,
                    reglas.ocupacion_objetivo_pct,
                ),
            )
        if reglas.radio_maximo_caminata_metros > UMBRAL_RADIO_CAMINATA_CORPORATIVO_M:
            excepciones.append(
                self._crear_excepcion(
                    "max_walking_radius_meters",
                    float(UMBRAL_RADIO_CAMINATA_CORPORATIVO_M),
                    float(reglas.radio_maximo_caminata_metros),
                ),
            )
        if reglas.tiempo_maximo_a_bordo_minutos > UMBRAL_TIEMPO_BORDO_CORPORATIVO_MIN:
            excepciones.append(
                self._crear_excepcion(
                    "max_onboard_minutes",
                    float(UMBRAL_TIEMPO_BORDO_CORPORATIVO_MIN),
                    float(reglas.tiempo_maximo_a_bordo_minutos),
                ),
            )
        if reglas.holgura_llegada_minutos < UMBRAL_HOLGURA_MINIMA_CORPORATIVA_MIN:
            excepciones.append(
                self._crear_excepcion(
                    "arrival_buffer_minutes",
                    float(UMBRAL_HOLGURA_MINIMA_CORPORATIVA_MIN),
                    float(reglas.holgura_llegada_minutos),
                ),
            )
        return excepciones

    def _crear_excepcion(
        self,
        nombre_parametro: str,
        umbral_corporativo: float,
        valor_solicitado: float,
    ) -> ExcepcionPlantilla:
        return ExcepcionPlantilla(
            excepcion_id=f"EXC-{str(uuid4())[:8].upper()}",
            nombre_parametro=nombre_parametro,
            umbral_corporativo=umbral_corporativo,
            valor_solicitado=valor_solicitado,
            estado=EstadoExcepcionPlantilla.PENDIENTE_SUPERVISOR,
            nivel_alerta=NivelAlertaExcepcion.AMBAR,
            aprobada_por=None,
        )
