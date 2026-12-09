from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import (
    EstadoRespuestaParseo,
    EstadoValidacionRegla,
    TipoReglaParseada,
)
from aplicacion.esquemas.base import ModeloContrato


class SolicitudParsearReglas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    instruccion_lenguaje_natural: str = Field(
        min_length=5,
        max_length=1000,
        alias="natural_language_instruction",
    )


class ReglaParseada(ModeloContrato):
    regla_id: str = Field(alias="rule_id")
    tipo_regla: TipoReglaParseada = Field(alias="rule_type")
    turnos_objetivo: list[str] = Field(default_factory=list, alias="target_shifts")
    parametros: dict[str, Any] = Field(default_factory=dict, alias="parameters")
    resumen_legible: str = Field(alias="human_readable_summary")
    puntaje_confianza: float = Field(ge=0.0, le=1.0, alias="confidence_score")
    estado_validacion: EstadoValidacionRegla = Field(alias="validation_status")
    confirmada_por_humano: bool = Field(default=False, alias="confirmed_by_human")


class DetalleConflictoRegla(ModeloContrato):
    regla_dura_infringida: str = Field(alias="hard_rule_violated")
    explicacion: str = Field(alias="explanation")
    ajuste_valido_sugerido: str = Field(alias="suggested_valid_adjustment")


class RespuestaParsearReglas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    estado: EstadoRespuestaParseo = Field(alias="status")
    libre_de_pii: bool = Field(alias="pii_screened_clean")
    politica_cero_retencion_aplicada: bool = Field(alias="zero_retention_policy_applied")
    reglas_propuestas: list[ReglaParseada] = Field(default_factory=list, alias="proposed_rules")
    pregunta_aclaracion: str | None = Field(default=None, alias="clarification_question")
    detalle_conflicto: DetalleConflictoRegla | None = Field(default=None, alias="conflict_detail")


class SolicitudExplicarRutas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    rutas_ids: list[str] | None = Field(default=None, alias="route_ids")
    idioma: str = Field(default="es-MX", alias="language")


class ExplicacionRutaIndividual(ModeloContrato):
    ruta_id: str = Field(alias="route_id")
    explicacion_es: str = Field(alias="explanation_es")
    puntos_destacados: list[str] = Field(default_factory=list, alias="key_highlights")
    nota_estado_nom087: str = Field(alias="nom087_status_note")


class RespuestaExplicarRutas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    pii_enviado_a_llm: Literal[False] = Field(default=False, alias="pii_sent_to_llm")
    resumen_ejecutivo: str = Field(alias="executive_summary")
    explicaciones_ruta: list[ExplicacionRutaIndividual] = Field(
        default_factory=list,
        alias="route_explanations",
    )
