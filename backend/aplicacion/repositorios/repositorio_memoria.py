from datetime import UTC, datetime
from uuid import UUID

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
from aplicacion.repositorios.plantillas_iniciales import construir_plantillas_oficiales


class RepositorioMemoria(RepositorioTraxCopilot):
    def __init__(self) -> None:
        self._escenarios: dict[UUID, EscenarioRespuesta] = {}
        self._pasajeros: dict[UUID, list[PasajeroAnonimizado]] = {}
        self._errores_demanda: dict[UUID, list[FilaErrorDemanda]] = {}
        self._plantillas: dict[str, PlantillaEstandar] = {}
        self._reglas_blandas: dict[UUID, ReglasBlandas] = {}
        self._excepciones: dict[UUID, list[ExcepcionPlantilla]] = {}
        self._auditorias: dict[UUID, ResultadoAuditoriaAsIs] = {}
        self._reglas_ia: dict[UUID, list[ReglaParseada]] = {}
        self._rutas: dict[UUID, list[PlanRuta]] = {}
        self._explicaciones: dict[UUID, RespuestaExplicarRutas] = {}
        self._bitacora: list[RegistroAuditoria] = []
        self._computos: list[RegistroComputoOptimizacion] = []

    def verificar_salud_bd(self) -> bool:
        return True

    def inicializar_esquema_y_semillas(self) -> None:
        if self._plantillas:
            return
        for plantilla in construir_plantillas_oficiales():
            self._plantillas[plantilla.plantilla_id] = plantilla

    def crear_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        self._escenarios[escenario.escenario_id] = escenario
        return escenario

    def obtener_escenario(self, escenario_id: UUID) -> EscenarioRespuesta | None:
        return self._escenarios.get(escenario_id)

    def listar_escenarios(
        self,
        estado: EstadoEscenario | None = None,
        region: str | None = None,
        limite: int = 20,
        desplazamiento: int = 0,
    ) -> tuple[int, list[EscenarioRespuesta]]:
        elementos = list(self._escenarios.values())
        if estado is not None:
            elementos = [item for item in elementos if item.estado == estado]
        if region:
            elementos = [item for item in elementos if item.region.lower() == region.lower()]
        elementos.sort(key=lambda item: item.creado_en, reverse=True)
        return (len(elementos), elementos[desplazamiento : desplazamiento + limite])

    def actualizar_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        self._escenarios[escenario.escenario_id] = escenario
        return escenario

    def guardar_demanda_anonimizada(
        self,
        escenario_id: UUID,
        pasajeros: list[PasajeroAnonimizado],
        errores: list[FilaErrorDemanda],
    ) -> None:
        self._pasajeros[escenario_id] = list(pasajeros)
        self._errores_demanda[escenario_id] = list(errores)

    def obtener_pasajeros_escenario(self, escenario_id: UUID) -> list[PasajeroAnonimizado]:
        return list(self._pasajeros.get(escenario_id, []))

    def obtener_errores_demanda(self, escenario_id: UUID) -> list[FilaErrorDemanda]:
        return list(self._errores_demanda.get(escenario_id, []))

    def listar_plantillas(
        self,
        tipo_perfil: TipoPerfilPlantilla | None = None,
    ) -> list[PlantillaEstandar]:
        elementos = list(self._plantillas.values())
        if tipo_perfil is not None:
            elementos = [item for item in elementos if item.tipo_perfil == tipo_perfil]
        return sorted(elementos, key=lambda item: item.plantilla_id)

    def obtener_plantilla(self, plantilla_id: str) -> PlantillaEstandar | None:
        return self._plantillas.get(plantilla_id)

    def guardar_plantilla(self, plantilla: PlantillaEstandar) -> PlantillaEstandar:
        self._plantillas[plantilla.plantilla_id] = plantilla
        return plantilla

    def guardar_reglas_blandas_escenario(
        self,
        escenario_id: UUID,
        reglas_blandas: ReglasBlandas,
        excepciones: list[ExcepcionPlantilla],
    ) -> None:
        self._reglas_blandas[escenario_id] = reglas_blandas
        self._excepciones[escenario_id] = list(excepciones)

    def obtener_reglas_blandas_escenario(self, escenario_id: UUID) -> ReglasBlandas | None:
        return self._reglas_blandas.get(escenario_id)

    def listar_excepciones_escenario(self, escenario_id: UUID) -> list[ExcepcionPlantilla]:
        return list(self._excepciones.get(escenario_id, []))

    def actualizar_excepcion_plantilla(
        self,
        escenario_id: UUID,
        excepcion: ExcepcionPlantilla,
    ) -> ExcepcionPlantilla | None:
        lista = self._excepciones.get(escenario_id, [])
        for indice, existente in enumerate(lista):
            if existente.excepcion_id == excepcion.excepcion_id:
                lista[indice] = excepcion
                return excepcion
        return None

    def guardar_auditoria_as_is(
        self,
        escenario_id: UUID,
        resultado: ResultadoAuditoriaAsIs,
    ) -> ResultadoAuditoriaAsIs:
        self._auditorias[escenario_id] = resultado
        return resultado

    def obtener_auditoria_as_is(self, escenario_id: UUID) -> ResultadoAuditoriaAsIs | None:
        return self._auditorias.get(escenario_id)

    def agregar_reglas_escenario(
        self,
        escenario_id: UUID,
        reglas: list[ReglaParseada],
    ) -> None:
        actuales = self._reglas_ia.setdefault(escenario_id, [])
        ids_existentes = {item.regla_id for item in actuales}
        for regla in reglas:
            if regla.regla_id not in ids_existentes:
                actuales.append(regla)

    def listar_reglas_escenario(self, escenario_id: UUID) -> list[ReglaParseada]:
        return list(self._reglas_ia.get(escenario_id, []))

    def actualizar_regla_escenario(
        self,
        escenario_id: UUID,
        regla: ReglaParseada,
    ) -> ReglaParseada | None:
        lista = self._reglas_ia.get(escenario_id, [])
        for indice, existente in enumerate(lista):
            if existente.regla_id == regla.regla_id:
                lista[indice] = regla
                return regla
        return None

    def guardar_rutas_escenario(
        self,
        escenario_id: UUID,
        rutas: list[PlanRuta],
        tiempo_computo_segundos: float,
    ) -> None:
        self._rutas[escenario_id] = list(rutas)
        total_pasajeros = sum(ruta.pasajeros_asignados for ruta in rutas)
        self._computos.append(
            RegistroComputoOptimizacion(
                escenario_id=escenario_id,
                cantidad_pasajeros=total_pasajeros,
                tiempo_computo_segundos=tiempo_computo_segundos,
                marca_tiempo=datetime.now(UTC),
            ),
        )

    def listar_rutas_escenario(
        self,
        escenario_id: UUID,
        turno_id: str | None = None,
        solo_candidatas_ev: bool | None = None,
    ) -> list[PlanRuta]:
        elementos = list(self._rutas.get(escenario_id, []))
        if turno_id:
            elementos = [item for item in elementos if item.turno_id == turno_id]
        if solo_candidatas_ev:
            elementos = [item for item in elementos if item.candidata_ev]
        return sorted(elementos, key=lambda item: item.ruta_id)

    def obtener_ruta(self, escenario_id: UUID, ruta_id: str) -> PlanRuta | None:
        for ruta in self._rutas.get(escenario_id, []):
            if ruta.ruta_id == ruta_id:
                return ruta
        return None

    def actualizar_ruta(self, escenario_id: UUID, ruta: PlanRuta) -> PlanRuta:
        lista = self._rutas.setdefault(escenario_id, [])
        for indice, existente in enumerate(lista):
            if existente.ruta_id == ruta.ruta_id:
                lista[indice] = ruta
                return ruta
        lista.append(ruta)
        return ruta

    def guardar_explicacion_rutas(
        self,
        escenario_id: UUID,
        explicacion: RespuestaExplicarRutas,
    ) -> None:
        self._explicaciones[escenario_id] = explicacion

    def registrar_auditoria(self, registro: RegistroAuditoria) -> RegistroAuditoria:
        self._bitacora.append(registro)
        return registro

    def listar_registros_auditoria(
        self,
        escenario_id: UUID | None = None,
        tipo_evento: str | None = None,
        limite: int = 50,
    ) -> list[RegistroAuditoria]:
        elementos = list(self._bitacora)
        if escenario_id is not None:
            elementos = [item for item in elementos if item.escenario_id == escenario_id]
        if tipo_evento:
            elementos = [item for item in elementos if item.tipo_evento == tipo_evento]
        elementos.sort(key=lambda item: item.marca_tiempo, reverse=True)
        return elementos[:limite]

    def obtener_registros_computo(self) -> list[RegistroComputoOptimizacion]:
        return list(self._computos)
