from enum import StrEnum
from uuid import UUID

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
    PREGUNTAR_IMPACTO = "PREGUNTAR_IMPACTO"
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


class TipoRegla(StrEnum):
    DURA = "DURA"
    BLANDA = "BLANDA"


class ReglaPlantilla(StrEnum):
    TIEMPO_MAXIMO_A_BORDO = "TIEMPO_MAXIMO_A_BORDO"
    OCUPACION_MINIMA = "OCUPACION_MINIMA"
    CAMINATA_MAXIMA = "CAMINATA_MAXIMA"
    HOLGURA_LLEGADA = "HOLGURA_LLEGADA"
    CERO_SOBRECUPO = "CERO_SOBRECUPO"
    CONDUCCION_CONTINUA_NOM087 = "CONDUCCION_CONTINUA_NOM087"
    OPTIMIZACION_INFACTIBLE = "OPTIMIZACION_INFACTIBLE"


class AlertaRegla(ModeloContrato):
    ruta_id: str | None = Field(default=None, alias="route_id")
    regla: ReglaPlantilla = Field(alias="rule")
    tipo_regla: TipoRegla = Field(alias="rule_type")
    semaforo: Semaforo = Field(alias="traffic_light")
    valor_obtenido: float | None = Field(default=None, alias="actual_value")
    limite: float | None = Field(default=None, alias="limit")
    mensaje: str = Field(alias="message")
    requiere_excepcion_supervisor: bool = Field(alias="requires_supervisor_exception")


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
    alertas_reglas: list[AlertaRegla] = Field(default_factory=list, alias="rule_alerts")
    semaforo: Semaforo | None = Field(default=None, alias="traffic_light")
    listo_para_optimizar: bool = Field(alias="ready_to_optimize")
    intencion: IntencionPlaneador | None = Field(default=None, alias="intent")
    confianza: float | None = Field(default=None, ge=0.0, le=1.0, alias="confidence")
    llm_usado: bool = Field(default=False, alias="llm_used")
    pii_enviada_llm: bool = Field(default=False, alias="pii_sent_to_llm")


class PreguntaAgente(ModeloContrato):
    numero_fila: int | None = Field(default=None, alias="row")
    dato_servicio: DatoServicio | None = Field(default=None, alias="service_data")
    pregunta: str = Field(alias="question")
    opciones: list[TipoAccionAgente] = Field(default_factory=list, alias="options")


class ResumenRutaCaso(ModeloContrato):
    ruta_id: str = Field(alias="route_id")
    tipo_vehiculo: str = Field(alias="vehicle_type")
    capacidad_vehiculo: int = Field(alias="vehicle_capacity")
    pasajeros_asignados: int = Field(alias="assigned_passengers")
    ocupacion_pct: float = Field(alias="occupancy_pct")
    total_paradas: int = Field(alias="stops")
    tiempo_maximo_a_bordo_minutos: int = Field(alias="max_onboard_minutes")
    semaforo: Semaforo = Field(alias="traffic_light")


class RespuestaCasoTraxion(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    total_colaboradores: int = Field(alias="total_collaborators")
    pasajeros_optimizados: int = Field(alias="optimized_passengers")
    total_unidades: int = Field(alias="units_total")
    unidades_por_tipo: dict[str, int] = Field(alias="units_by_type")
    total_paradas: int = Field(alias="stops_total")
    tiempo_maximo_a_bordo_minutos: int | None = Field(alias="max_onboard_minutes")
    limite_a_bordo_plantilla_minutos: int = Field(alias="onboard_limit_minutes")
    preguntas_agente: list[PreguntaAgente] = Field(alias="agent_questions")
    rutas: list[ResumenRutaCaso] = Field(alias="routes")
    alertas_reglas: list[AlertaRegla] = Field(alias="rule_alerts")
    semaforo: Semaforo = Field(alias="traffic_light")
    resumen: str = Field(alias="summary")
