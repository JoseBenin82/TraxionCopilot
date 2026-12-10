from enum import StrEnum

from pydantic import Field

from aplicacion.esquemas.base import ModeloContrato


class EstadoAgente(StrEnum):
    FALTA_DATO_SERVICIO = "FALTA_DATO_SERVICIO"
    FALTA_UBICACION = "FALTA_UBICACION"
    LISTO_PARA_OPTIMIZAR = "LISTO_PARA_OPTIMIZAR"
    REGLA_NO_CUMPLIBLE = "REGLA_NO_CUMPLIBLE"
    COMPLETO = "COMPLETO"


class DatoServicio(StrEnum):
    PLANTILLA = "PLANTILLA"
    PLANTA_DESTINO = "PLANTA_DESTINO"
    HORA_ENTRADA = "HORA_ENTRADA"
    FLOTA = "FLOTA"
    PRIORIDAD = "PRIORIDAD"
    PADRON = "PADRON"


class PrioridadServicio(StrEnum):
    MENOS_COSTO = "MENOS_COSTO"
    MENOS_TIEMPO_A_BORDO = "MENOS_TIEMPO_A_BORDO"


class TipoAccionAgente(StrEnum):
    RESPONDER_DATO_SERVICIO = "ANSWER_SERVICE_QUESTION"
    DAR_DIRECCION = "PROVIDE_ADDRESS"
    USAR_COLONIA = "USE_NEIGHBORHOOD"
    EXCLUIR = "EXCLUDE"


class IntencionPlaneador(StrEnum):
    DAR_DIRECCION = "DAR_DIRECCION"
    USAR_COLONIA = "USAR_COLONIA"
    EXCLUIR_REGISTRO = "EXCLUIR_REGISTRO"
    RESPONDER_DATO_SERVICIO = "RESPONDER_DATO_SERVICIO"
    PREGUNTAR_ESTADO = "PREGUNTAR_ESTADO"
    PREGUNTAR_POR_QUE = "PREGUNTAR_POR_QUE"
    CONFIRMAR = "CONFIRMAR"
    CANCELAR = "CANCELAR"
    SALUDO = "SALUDO"
    AYUDA = "AYUDA"
    DESCONOCIDA = "DESCONOCIDA"


class TipoRiesgo(StrEnum):
    UBICACION_APROXIMADA = "UBICACION_APROXIMADA"


class Semaforo(StrEnum):
    VERDE = "VERDE"
    AMARILLO = "AMARILLO"
    ROJO = "ROJO"


class RegistroPendiente(ModeloContrato):
    numero_fila: int = Field(ge=1, alias="row")
    motivo: str = Field(alias="reason")
    turno_id: str | None = Field(default=None, alias="shift_id")
    colonia_referencia: str | None = Field(default=None, alias="neighborhood_hint")


class BanderaRiesgo(ModeloContrato):
    numero_fila: int = Field(ge=1, alias="row")
    tipo: TipoRiesgo = Field(alias="type")


class AccionAgente(ModeloContrato):
    tipo: TipoAccionAgente = Field(alias="type")
    numero_fila: int | None = Field(default=None, ge=1, alias="row")
    valor: str | None = Field(default=None, max_length=300, alias="value")


class SolicitudChatAgente(ModeloContrato):
    mensaje: str | None = Field(default=None, max_length=500, alias="message")
    accion: AccionAgente | None = Field(default=None, alias="action")


class RespuestaChatAgente(ModeloContrato):
    estado_agente: EstadoAgente = Field(alias="agent_state")
    mensaje_asistente: str = Field(alias="assistant_message")
    dato_faltante: DatoServicio | None = Field(default=None, alias="missing_service_data")
    registros_pendientes: list[RegistroPendiente] = Field(
        default_factory=list,
        alias="pending_items",
    )
    registros_excluidos: list[RegistroPendiente] = Field(
        default_factory=list,
        alias="excluded_items",
    )
    opciones: list[TipoAccionAgente] = Field(default_factory=list, alias="options")
    respuestas_sugeridas: list[str] = Field(default_factory=list, alias="suggested_answers")
    banderas_riesgo: list[BanderaRiesgo] = Field(default_factory=list, alias="risk_flags")
    listo_para_optimizar: bool = Field(alias="ready_to_optimize")
    intencion: IntencionPlaneador | None = Field(default=None, alias="intent")
    confianza: float | None = Field(default=None, ge=0.0, le=1.0, alias="confidence")
    llm_usado: bool = Field(default=False, alias="llm_used")
    pii_enviada_llm: bool = Field(default=False, alias="pii_sent_to_llm")
