from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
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


@dataclass(frozen=True)
class PasajeroAnonimizado:
    token_pasajero: str
    escenario_id: UUID
    turno_id: str
    latitud_nodo: float
    longitud_nodo: float


@dataclass(frozen=True)
class FilaErrorDemanda:
    numero_fila: int
    motivo: str
    contenido_sanitizado: str


@dataclass(frozen=True)
class RegistroComputoOptimizacion:
    escenario_id: UUID
    cantidad_pasajeros: int
    tiempo_computo_segundos: float
    marca_tiempo: datetime


class RepositorioTraxCopilot(ABC):
    @abstractmethod
    def verificar_salud_bd(self) -> bool:
        pass

    @abstractmethod
    def inicializar_esquema_y_semillas(self) -> None:
        pass

    @abstractmethod
    def crear_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        pass

    @abstractmethod
    def obtener_escenario(self, escenario_id: UUID) -> EscenarioRespuesta | None:
        pass

    @abstractmethod
    def listar_escenarios(
        self,
        estado: EstadoEscenario | None = None,
        region: str | None = None,
        limite: int = 20,
        desplazamiento: int = 0,
    ) -> tuple[int, list[EscenarioRespuesta]]:
        pass

    @abstractmethod
    def actualizar_escenario(self, escenario: EscenarioRespuesta) -> EscenarioRespuesta:
        pass

    @abstractmethod
    def guardar_demanda_anonimizada(
        self,
        escenario_id: UUID,
        pasajeros: list[PasajeroAnonimizado],
        errores: list[FilaErrorDemanda],
    ) -> None:
        pass

    @abstractmethod
    def obtener_pasajeros_escenario(self, escenario_id: UUID) -> list[PasajeroAnonimizado]:
        pass

    @abstractmethod
    def obtener_errores_demanda(self, escenario_id: UUID) -> list[FilaErrorDemanda]:
        pass

    @abstractmethod
    def listar_plantillas(
        self,
        tipo_perfil: TipoPerfilPlantilla | None = None,
    ) -> list[PlantillaEstandar]:
        pass

    @abstractmethod
    def obtener_plantilla(self, plantilla_id: str) -> PlantillaEstandar | None:
        pass

    @abstractmethod
    def guardar_plantilla(self, plantilla: PlantillaEstandar) -> PlantillaEstandar:
        pass

    @abstractmethod
    def guardar_reglas_blandas_escenario(
        self,
        escenario_id: UUID,
        reglas_blandas: ReglasBlandas,
        excepciones: list[ExcepcionPlantilla],
    ) -> None:
        pass

    @abstractmethod
    def obtener_reglas_blandas_escenario(self, escenario_id: UUID) -> ReglasBlandas | None:
        pass

    @abstractmethod
    def listar_excepciones_escenario(self, escenario_id: UUID) -> list[ExcepcionPlantilla]:
        pass

    @abstractmethod
    def actualizar_excepcion_plantilla(
        self,
        escenario_id: UUID,
        excepcion: ExcepcionPlantilla,
    ) -> ExcepcionPlantilla | None:
        pass

    @abstractmethod
    def guardar_auditoria_as_is(
        self,
        escenario_id: UUID,
        resultado: ResultadoAuditoriaAsIs,
    ) -> ResultadoAuditoriaAsIs:
        pass

    @abstractmethod
    def obtener_auditoria_as_is(self, escenario_id: UUID) -> ResultadoAuditoriaAsIs | None:
        pass

    @abstractmethod
    def agregar_reglas_escenario(
        self,
        escenario_id: UUID,
        reglas: list[ReglaParseada],
    ) -> None:
        pass

    @abstractmethod
    def listar_reglas_escenario(self, escenario_id: UUID) -> list[ReglaParseada]:
        pass

    @abstractmethod
    def actualizar_regla_escenario(
        self,
        escenario_id: UUID,
        regla: ReglaParseada,
    ) -> ReglaParseada | None:
        pass

    @abstractmethod
    def guardar_rutas_escenario(
        self,
        escenario_id: UUID,
        rutas: list[PlanRuta],
        tiempo_computo_segundos: float,
    ) -> None:
        pass

    @abstractmethod
    def listar_rutas_escenario(
        self,
        escenario_id: UUID,
        turno_id: str | None = None,
        solo_candidatas_ev: bool | None = None,
    ) -> list[PlanRuta]:
        pass

    @abstractmethod
    def obtener_ruta(self, escenario_id: UUID, ruta_id: str) -> PlanRuta | None:
        pass

    @abstractmethod
    def actualizar_ruta(self, escenario_id: UUID, ruta: PlanRuta) -> PlanRuta:
        pass

    @abstractmethod
    def guardar_explicacion_rutas(
        self,
        escenario_id: UUID,
        explicacion: RespuestaExplicarRutas,
    ) -> None:
        pass

    @abstractmethod
    def registrar_auditoria(self, registro: RegistroAuditoria) -> RegistroAuditoria:
        pass

    @abstractmethod
    def listar_registros_auditoria(
        self,
        escenario_id: UUID | None = None,
        tipo_evento: str | None = None,
        limite: int = 50,
    ) -> list[RegistroAuditoria]:
        pass

    @abstractmethod
    def obtener_registros_computo(self) -> list[RegistroComputoOptimizacion]:
        pass
