from collections.abc import Sequence
from dataclasses import dataclass

from aplicacion.esquemas.agente_copiloto import (
    AlertaRegla,
    DatoServicio,
    EstadoAgente,
    RegistroPendiente,
)
from aplicacion.servicios.agente_copiloto.cuestionario_servicio import (
    ContextoServicio,
    primer_paso_faltante,
)

ESTADOS_SIN_FALTANTES: frozenset[EstadoAgente] = frozenset(
    {
        EstadoAgente.LISTO_PARA_OPTIMIZAR,
        EstadoAgente.REGLA_NO_CUMPLIBLE,
        EstadoAgente.COMPLETO,
    },
)


@dataclass(frozen=True)
class ResultadoAgente:
    estado: EstadoAgente
    motivo: str
    dato_faltante: DatoServicio | None = None
    registros_pendientes: tuple[RegistroPendiente, ...] = ()
    alertas: tuple[AlertaRegla, ...] = ()
    total_rutas: int = 0


def evaluar_estado_agente(
    contexto: ContextoServicio,
    pendientes: Sequence[RegistroPendiente],
) -> ResultadoAgente:
    paso = primer_paso_faltante(contexto)
    if paso is not None:
        return ResultadoAgente(
            estado=EstadoAgente.FALTA_DATO_SERVICIO,
            motivo=paso.pregunta,
            dato_faltante=paso.dato,
            registros_pendientes=tuple(pendientes),
        )
    if pendientes:
        return ResultadoAgente(
            estado=EstadoAgente.FALTA_UBICACION,
            motivo=f"Hay {len(pendientes)} registro(s) sin ubicación válida en el padrón.",
            registros_pendientes=tuple(pendientes),
        )
    return ResultadoAgente(
        estado=EstadoAgente.LISTO_PARA_OPTIMIZAR,
        motivo="Los datos del servicio y del padrón están completos.",
    )


def evaluar_resultado_optimizacion(
    alertas: Sequence[AlertaRegla],
    total_rutas: int,
) -> ResultadoAgente:
    if alertas:
        return ResultadoAgente(
            estado=EstadoAgente.REGLA_NO_CUMPLIBLE,
            motivo=f"Hay {len(alertas)} regla(s) de la plantilla que no se cumplen.",
            alertas=tuple(alertas),
            total_rutas=total_rutas,
        )
    return ResultadoAgente(
        estado=EstadoAgente.COMPLETO,
        motivo="Todas las rutas cumplen las reglas de la plantilla.",
        total_rutas=total_rutas,
    )


def puede_optimizar(resultado: ResultadoAgente) -> bool:
    return resultado.estado in ESTADOS_SIN_FALTANTES
