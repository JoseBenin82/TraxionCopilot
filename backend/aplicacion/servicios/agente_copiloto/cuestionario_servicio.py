import re
from collections.abc import Callable
from dataclasses import dataclass

from aplicacion.esquemas.agente_copiloto import DatoServicio, PrioridadServicio
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.servicios.agente_copiloto.capa_procesamiento import (
    normalizar_texto,
    quitar_acentos,
)

PATRON_HORA = re.compile(
    r"(?<![\d:])(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?(?![\d:])",
)
PALABRAS_MENOS_COSTO: tuple[str, ...] = ("costo", "barato", "economic", "ahorr", "dinero")
PALABRAS_MENOS_TIEMPO: tuple[str, ...] = ("tiempo", "rapido", "a bordo", "duracion", "comodidad")


@dataclass(frozen=True)
class ContextoServicio:
    plantilla_id: str | None
    nombre_destino: str | None
    horas_entrada: tuple[str, ...]
    asientos_disponibles: int
    prioridad: PrioridadServicio | None
    registros_padron: int


@dataclass(frozen=True)
class PasoServicio:
    dato: DatoServicio
    pregunta: str
    esta_resuelto: Callable[[ContextoServicio], bool]


def _tiene_plantilla(contexto: ContextoServicio) -> bool:
    return bool(contexto.plantilla_id)


def _tiene_destino(contexto: ContextoServicio) -> bool:
    return bool(contexto.nombre_destino)


def _tiene_hora_entrada(contexto: ContextoServicio) -> bool:
    return bool(contexto.horas_entrada)


def _tiene_flota(contexto: ContextoServicio) -> bool:
    return contexto.asientos_disponibles > 0


def _tiene_prioridad(contexto: ContextoServicio) -> bool:
    return contexto.prioridad is not None


def _tiene_padron(contexto: ContextoServicio) -> bool:
    return contexto.registros_padron > 0


PASOS_SERVICIO: tuple[PasoServicio, ...] = (
    PasoServicio(
        DatoServicio.PLANTILLA,
        "¿Qué tipo de servicio es? Asigna la plantilla de estándares "
        "(por ejemplo, TPL-IND-01 para planta industrial).",
        _tiene_plantilla,
    ),
    PasoServicio(
        DatoServicio.PLANTA_DESTINO,
        "¿A qué planta o sede llegan los colaboradores?",
        _tiene_destino,
    ),
    PasoServicio(
        DatoServicio.HORA_ENTRADA,
        "¿A qué hora es la entrada del turno? (por ejemplo, 06:00)",
        _tiene_hora_entrada,
    ),
    PasoServicio(
        DatoServicio.FLOTA,
        "¿Qué flota hay disponible? Indica tipo de unidad, capacidad y cantidad.",
        _tiene_flota,
    ),
    PasoServicio(
        DatoServicio.PRIORIDAD,
        "¿Qué priorizamos en este servicio: menos costo o menos tiempo a bordo?",
        _tiene_prioridad,
    ),
    PasoServicio(
        DatoServicio.PADRON,
        "Aún no hay padrón de colaboradores. Carga el archivo CSV o XLSX para revisarlo.",
        _tiene_padron,
    ),
)


def construir_contexto_servicio(
    escenario: EscenarioRespuesta,
    prioridad: PrioridadServicio | None,
    registros_padron: int,
) -> ContextoServicio:
    asientos = sum(
        flota.capacidad * flota.cantidad
        for patio in escenario.patios
        for flota in patio.flota_disponible
    )
    return ContextoServicio(
        plantilla_id=escenario.plantilla_id,
        nombre_destino=escenario.nombre_destino,
        horas_entrada=tuple(turno.hora_llegada for turno in escenario.turnos),
        asientos_disponibles=asientos,
        prioridad=prioridad,
        registros_padron=registros_padron,
    )


def primer_paso_faltante(contexto: ContextoServicio) -> PasoServicio | None:
    return next((paso for paso in PASOS_SERVICIO if not paso.esta_resuelto(contexto)), None)


def normalizar_hora_entrada(texto: str) -> str | None:
    coincidencia = PATRON_HORA.search(quitar_acentos(texto.lower()))
    if coincidencia is None:
        return None
    hora = int(coincidencia.group(1))
    minutos = int(coincidencia.group(2) or 0)
    sufijo = coincidencia.group(3) or ""
    if sufijo.startswith("p") and hora < 12:
        hora += 12
    if sufijo.startswith("a") and hora == 12:
        hora = 0
    if hora > 23 or minutos > 59:
        return None
    return f"{hora:02d}:{minutos:02d}"


def interpretar_prioridad(texto: str) -> PrioridadServicio | None:
    texto_norm = normalizar_texto(texto)
    pide_costo = any(palabra in texto_norm for palabra in PALABRAS_MENOS_COSTO)
    pide_tiempo = any(palabra in texto_norm for palabra in PALABRAS_MENOS_TIEMPO)
    if pide_costo == pide_tiempo:
        return None
    return PrioridadServicio.MENOS_COSTO if pide_costo else PrioridadServicio.MENOS_TIEMPO_A_BORDO
