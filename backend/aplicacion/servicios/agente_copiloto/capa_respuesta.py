import re
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache

from aplicacion.esquemas.agente_copiloto import IntencionPlaneador, PrioridadServicio
from aplicacion.servicios.agente_copiloto.capa_datos import (
    MENSAJE_ACLARACION,
    MENSAJES_BASE,
    obtener_datos_entrenamiento,
)
from aplicacion.servicios.agente_copiloto.capa_inteligencia import RedNeuronalIntenciones
from aplicacion.servicios.agente_copiloto.capa_procesamiento import (
    ProcesadorTexto,
    normalizar_texto,
)
from aplicacion.servicios.agente_copiloto.catalogo_colonias import encontrar_colonia_en_texto
from aplicacion.servicios.agente_copiloto.cuestionario_servicio import (
    interpretar_prioridad,
    normalizar_hora_entrada,
)

UMBRAL_CONFIANZA_INTENCION = 0.6
CONFIANZA_REGLA = 1.0
PATRON_FILA = re.compile(r"\b(?:fila|registro|renglon)\s*(?:numero\s*)?(\d{1,6})\b")
PATRON_EXCLUIR = re.compile(r"\bexclu\w*")
PATRON_PALABRA_DIRECCION = re.compile(
    r"\b(?:calle|avenida|av|cerrada|privada|andador|callejon|manzana|mz|lote|lt|"
    r"num|numero|cp|carretera|boulevard|blvd)\b",
)
PATRON_DIGITO = re.compile(r"\d")
PATRON_PISTA_HORA = re.compile(r"\b(?:entrada|entran|a las|hora|am|pm|a m|p m)\b")
PATRON_CODIGO_PLANTILLA = re.compile(r"\bTPL-[A-Z]+-\d+\b", re.IGNORECASE)
PATRON_IMPACTO = re.compile(
    r"\b(?:kpis?|indicador\w*|impacto|emision\w*|co2\w*|carbono|diesel|litros?|"
    r"electric\w*|ahorro\w*|costos?|gastos?)\b|"
    r"\bcuant\w*\s+(?:cuesta\w*|ahorr\w*|gast\w*|contamin\w*)",
)
PATRON_PRIORIDAD_COSTO = re.compile(
    r"\b(?:menos|bajar|reducir|ahorrar|prioriz\w*)\s+(?:el\s+)?costos?\b"
)


class FuenteInterpretacion(StrEnum):
    REGLA = "REGLA"
    RED_NEURONAL = "RED_NEURONAL"
    SIN_VOCABULARIO = "SIN_VOCABULARIO"


@dataclass(frozen=True)
class InterpretacionMensaje:
    intencion: IntencionPlaneador
    confianza: float
    fuente: FuenteInterpretacion
    numero_fila: int | None = None
    hora_entrada: str | None = None
    prioridad: PrioridadServicio | None = None
    colonia: str | None = None

    @property
    def requiere_aclaracion(self) -> bool:
        return self.intencion == IntencionPlaneador.DESCONOCIDA


def _es_direccion_escrita(texto_norm: str) -> bool:
    return bool(PATRON_PALABRA_DIRECCION.search(texto_norm) and PATRON_DIGITO.search(texto_norm))


def _extraer_hora_entrada(mensaje: str, texto_norm: str) -> str | None:
    if not PATRON_PISTA_HORA.search(texto_norm):
        return None
    return normalizar_hora_entrada(mensaje)


def _es_pregunta_de_impacto(texto_norm: str) -> bool:
    if PATRON_PRIORIDAD_COSTO.search(texto_norm):
        return False
    return bool(PATRON_IMPACTO.search(texto_norm))


def detectar_intencion_por_reglas(mensaje: str, texto_norm: str) -> IntencionPlaneador | None:
    if PATRON_EXCLUIR.search(texto_norm):
        return IntencionPlaneador.EXCLUIR_REGISTRO
    if _es_direccion_escrita(texto_norm):
        return IntencionPlaneador.DAR_DIRECCION
    if PATRON_CODIGO_PLANTILLA.search(mensaje):
        return IntencionPlaneador.RESPONDER_DATO_SERVICIO
    if _es_pregunta_de_impacto(texto_norm):
        return IntencionPlaneador.PREGUNTAR_IMPACTO
    if _extraer_hora_entrada(mensaje, texto_norm):
        return IntencionPlaneador.RESPONDER_DATO_SERVICIO
    return None


def _extraer_numero_fila(texto_norm: str) -> int | None:
    coincidencia = PATRON_FILA.search(texto_norm)
    return int(coincidencia.group(1)) if coincidencia else None


def redactar_mensaje_base(interpretacion: InterpretacionMensaje) -> str | None:
    if interpretacion.requiere_aclaracion:
        return MENSAJE_ACLARACION
    return MENSAJES_BASE.get(interpretacion.intencion)


class InterpreteMensajes:
    def __init__(
        self,
        procesador: ProcesadorTexto,
        red_neuronal: RedNeuronalIntenciones,
        umbral_confianza: float = UMBRAL_CONFIANZA_INTENCION,
    ) -> None:
        self._procesador = procesador
        self._red_neuronal = red_neuronal
        self._umbral_confianza = umbral_confianza

    def entrenar(self) -> None:
        datos = obtener_datos_entrenamiento()
        textos = [texto for texto, _ in datos]
        etiquetas = [etiqueta for _, etiqueta in datos]
        self._procesador.entrenar(textos)
        self._red_neuronal.entrenar(self._procesador.vectorizar(textos), etiquetas)

    def interpretar(self, mensaje: str) -> InterpretacionMensaje:
        texto_norm = normalizar_texto(mensaje)
        intencion, confianza, fuente = self._clasificar(mensaje, texto_norm)
        colonia = encontrar_colonia_en_texto(texto_norm)
        return InterpretacionMensaje(
            intencion=intencion,
            confianza=confianza,
            fuente=fuente,
            numero_fila=_extraer_numero_fila(texto_norm),
            hora_entrada=_extraer_hora_entrada(mensaje, texto_norm),
            prioridad=interpretar_prioridad(mensaje),
            colonia=colonia.nombre if colonia else None,
        )

    def _clasificar(
        self,
        mensaje: str,
        texto_norm: str,
    ) -> tuple[IntencionPlaneador, float, FuenteInterpretacion]:
        intencion_regla = detectar_intencion_por_reglas(mensaje, texto_norm)
        if intencion_regla is not None:
            return (intencion_regla, CONFIANZA_REGLA, FuenteInterpretacion.REGLA)
        if not self._procesador.tiene_vocabulario_conocido(mensaje):
            return (IntencionPlaneador.DESCONOCIDA, 0.0, FuenteInterpretacion.SIN_VOCABULARIO)
        intencion, confianza = self._red_neuronal.predecir(self._procesador.vectorizar([mensaje]))
        if confianza < self._umbral_confianza:
            intencion = IntencionPlaneador.DESCONOCIDA.value
        return (
            IntencionPlaneador(intencion),
            round(confianza, 4),
            FuenteInterpretacion.RED_NEURONAL,
        )


@lru_cache(maxsize=1)
def obtener_interprete_entrenado() -> InterpreteMensajes:
    interprete = InterpreteMensajes(ProcesadorTexto(), RedNeuronalIntenciones())
    interprete.entrenar()
    return interprete
