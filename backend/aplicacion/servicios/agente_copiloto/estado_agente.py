from collections.abc import Sequence
from dataclasses import dataclass

from aplicacion.esquemas.agente_copiloto import DatoServicio, EstadoAgente, RegistroPendiente
from aplicacion.servicios.agente_copiloto.cuestionario_servicio import (
    ContextoServicio,
    primer_paso_faltante,
)


@dataclass(frozen=True)
class ResultadoAgente:
    estado: EstadoAgente
    motivo: str
    dato_faltante: DatoServicio | None = None
    registros_pendientes: tuple[RegistroPendiente, ...] = ()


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


def puede_optimizar(resultado: ResultadoAgente) -> bool:
    return resultado.estado == EstadoAgente.LISTO_PARA_OPTIMIZAR
