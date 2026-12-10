from dataclasses import dataclass, field
from threading import Lock
from uuid import UUID

from aplicacion.esquemas.agente_copiloto import (
    AlertaRegla,
    BanderaRiesgo,
    PrioridadServicio,
    RegistroPendiente,
)


@dataclass
class SesionAgente:
    prioridad: PrioridadServicio | None = None
    registros_excluidos: dict[int, RegistroPendiente] = field(default_factory=dict)
    banderas_riesgo: dict[int, BanderaRiesgo] = field(default_factory=dict)
    alerta_infactibilidad: AlertaRegla | None = None


# DEBT-AG-03: las sesiones viven en memoria del proceso. En Vercel (serverless) se pierden
# entre invocaciones; para produccion deben persistirse en el repositorio.
class AlmacenSesionesAgente:
    def __init__(self) -> None:
        self._sesiones: dict[UUID, SesionAgente] = {}
        self._candado = Lock()

    def obtener_o_crear(self, escenario_id: UUID) -> SesionAgente:
        with self._candado:
            return self._sesiones.setdefault(escenario_id, SesionAgente())
