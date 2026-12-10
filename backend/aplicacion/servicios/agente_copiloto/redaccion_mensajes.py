from collections.abc import Sequence
from dataclasses import dataclass

from aplicacion.esquemas.agente_copiloto import (
    DatoServicio,
    EstadoAgente,
    RegistroPendiente,
    TipoAccionAgente,
)
from aplicacion.servicios.agente_copiloto.estado_agente import ResultadoAgente

RESPUESTAS_PRIORIDAD: tuple[str, ...] = ("Menos costo", "Menos tiempo a bordo")


@dataclass(frozen=True)
class ResumenDemanda:
    total_pasajeros: int
    total_excluidos: int
    total_aproximados: int


def _contar(cantidad: int, singular: str, plural: str) -> str:
    return f"{cantidad} {singular if cantidad == 1 else plural}"


def _redactar_falta_dato(resultado: ResultadoAgente, plantillas: Sequence[str]) -> str:
    if resultado.dato_faltante == DatoServicio.PLANTILLA and plantillas:
        return f"{resultado.motivo} Disponibles: {', '.join(plantillas)}."
    return resultado.motivo


def _introducir_pendientes(pendientes: Sequence[RegistroPendiente]) -> str:
    primero = pendientes[0]
    motivo = primero.motivo.rstrip(".")
    if len(pendientes) == 1:
        return f"Queda 1 registro sin ubicación válida, la fila {primero.numero_fila}: {motivo}."
    filas = ", ".join(str(pendiente.numero_fila) for pendiente in pendientes)
    return (
        f"Hay {len(pendientes)} registros sin ubicación válida (filas {filas}). "
        f"Empecemos con la fila {primero.numero_fila}: {motivo}."
    )


def _redactar_falta_ubicacion(pendientes: Sequence[RegistroPendiente]) -> str:
    primero = pendientes[0]
    introduccion = _introducir_pendientes(pendientes)
    if primero.colonia_referencia:
        return (
            f"{introduccion} Trae la colonia de referencia {primero.colonia_referencia}. "
            "¿Escribes la dirección, uso las coordenadas aproximadas de la colonia o lo "
            "excluyo para el coordinador?"
        )
    return (
        f"{introduccion} No trae colonia de referencia. "
        "¿Escribes la dirección o lo excluyo para el coordinador?"
    )


def _redactar_listo(resumen: ResumenDemanda) -> str:
    partes = [f"Todo listo para optimizar: {resumen.total_pasajeros} pasajeros con ubicación."]
    if resumen.total_excluidos:
        partes.append(
            _contar(resumen.total_excluidos, "registro queda", "registros quedan")
            + " para el coordinador."
        )
    if resumen.total_aproximados:
        partes.append(
            _contar(resumen.total_aproximados, "pasajero tiene", "pasajeros tienen")
            + " ubicación aproximada por colonia."
        )
    return " ".join(partes)


def redactar_estado(
    resultado: ResultadoAgente,
    resumen: ResumenDemanda,
    plantillas: Sequence[str],
) -> str:
    if resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO:
        return _redactar_falta_dato(resultado, plantillas)
    if resultado.estado == EstadoAgente.FALTA_UBICACION:
        return _redactar_falta_ubicacion(resultado.registros_pendientes)
    return _redactar_listo(resumen)


def opciones_para(resultado: ResultadoAgente) -> list[TipoAccionAgente]:
    if resultado.estado == EstadoAgente.FALTA_DATO_SERVICIO:
        return [TipoAccionAgente.RESPONDER_DATO_SERVICIO]
    if resultado.estado != EstadoAgente.FALTA_UBICACION:
        return []
    opciones = [TipoAccionAgente.DAR_DIRECCION]
    if resultado.registros_pendientes[0].colonia_referencia:
        opciones.append(TipoAccionAgente.USAR_COLONIA)
    opciones.append(TipoAccionAgente.EXCLUIR)
    return opciones


def respuestas_sugeridas_para(resultado: ResultadoAgente, plantillas: Sequence[str]) -> list[str]:
    if resultado.dato_faltante == DatoServicio.PLANTILLA:
        return list(plantillas)
    if resultado.dato_faltante == DatoServicio.PRIORIDAD:
        return list(RESPUESTAS_PRIORIDAD)
    return []
