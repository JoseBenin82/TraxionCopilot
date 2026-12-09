from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import (
    EstadoAsignacionPlantilla,
    EstadoExcepcionPlantilla,
    ModoObjetivo,
    NivelAlertaExcepcion,
    TipoPerfilPlantilla,
)
from aplicacion.esquemas.base import ModeloContrato


class ReglasDuras(ModeloContrato):
    cero_sobrecupo: Literal[True] = Field(default=True, alias="zero_overcapacity")
    aplicar_nom087: Literal[True] = Field(default=True, alias="enforce_nom087_sct_2_2017")
    aplicar_jornada_lft: Literal[True] = Field(default=True, alias="enforce_lft_workday")
    minutos_maximos_conduccion_continua: int = Field(
        default=300,
        ge=60,
        le=300,
        alias="max_continuous_driving_minutes",
    )
    minutos_descanso_obligatorio: int = Field(
        default=30,
        ge=30,
        le=120,
        alias="mandatory_rest_minutes",
    )
    zonas_restringidas_ids: list[str] = Field(default_factory=list, alias="restricted_zone_ids")


class ReglasBlandas(ModeloContrato):
    radio_maximo_caminata_metros: int = Field(
        default=600,
        ge=100,
        le=1500,
        alias="max_walking_radius_meters",
    )
    tiempo_maximo_a_bordo_minutos: int = Field(
        default=60,
        ge=15,
        le=120,
        alias="max_onboard_minutes",
    )
    ocupacion_objetivo_pct: float = Field(
        default=85.0,
        ge=50.0,
        le=100.0,
        alias="target_occupancy_pct",
    )
    ocupacion_minima_sin_justificacion_pct: float = Field(
        default=65.0,
        ge=40.0,
        le=95.0,
        alias="min_occupancy_without_justification_pct",
    )
    holgura_llegada_minutos: int = Field(
        default=15,
        ge=5,
        le=60,
        alias="arrival_buffer_minutes",
    )
    maximo_km_diarios_candidata_ev: float = Field(
        default=120.0,
        ge=30.0,
        le=300.0,
        alias="ev_candidate_max_daily_km",
    )


class SolicitudCrearPlantilla(ModeloContrato):
    nombre: str = Field(min_length=3, max_length=200, alias="name")
    tipo_perfil: TipoPerfilPlantilla = Field(alias="profile_type")
    modo_objetivo: ModoObjetivo = Field(
        default=ModoObjetivo.MINIMIZAR_COSTO_KM,
        alias="objective_mode",
    )
    reglas_duras: ReglasDuras = Field(alias="hard_rules")
    reglas_blandas: ReglasBlandas = Field(alias="soft_rules")


class PlantillaEstandar(SolicitudCrearPlantilla):
    plantilla_id: str = Field(alias="template_id")
    version: str = Field(alias="version")
    activa: bool = Field(default=True, alias="active")
    actualizada_en: datetime = Field(alias="updated_at")


class SolicitudAsignarPlantilla(ModeloContrato):
    plantilla_id: str = Field(min_length=1, alias="template_id")
    sobrescritura_reglas_blandas: ReglasBlandas | None = Field(
        default=None,
        alias="soft_rule_overrides",
    )
    justificacion_excepcion: str | None = Field(default=None, alias="exception_justification")


class ExcepcionPlantilla(ModeloContrato):
    excepcion_id: str = Field(alias="exception_id")
    nombre_parametro: str = Field(alias="parameter_name")
    umbral_corporativo: float = Field(alias="corporate_threshold")
    valor_solicitado: float = Field(alias="requested_value")
    estado: EstadoExcepcionPlantilla = Field(alias="status")
    nivel_alerta: NivelAlertaExcepcion = Field(
        default=NivelAlertaExcepcion.AMBAR,
        alias="alert_level",
    )
    aprobada_por: str | None = Field(default=None, alias="approved_by")


class RespuestaAsignarPlantilla(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    plantilla_id: str = Field(alias="template_id")
    version_plantilla: str = Field(alias="template_version")
    estado: EstadoAsignacionPlantilla = Field(alias="status")
    excepciones: list[ExcepcionPlantilla] = Field(default_factory=list, alias="exceptions")


class SolicitudAprobarExcepcion(ModeloContrato):
    aprobada: bool = Field(alias="approved")
    justificacion: str = Field(min_length=5, max_length=500, alias="justification")
