from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import (
    EstadoDespachoTaas,
    SistemaDestinoTaas,
    TipoLineaBaseComparativa,
    TipoVehiculo,
)
from aplicacion.esquemas.base import ModeloContrato
from aplicacion.esquemas.optimizacion import ParadaRuta


class MetricasOperacion(ModeloContrato):
    puntaje_estandarizacion_antes: float = Field(alias="standardization_score_before")
    puntaje_estandarizacion_despues: float = Field(alias="standardization_score_after")
    unidades_requeridas_antes: int = Field(alias="units_required_before")
    unidades_requeridas_despues: int = Field(alias="units_required_after")
    ocupacion_promedio_pct_antes: float = Field(alias="avg_occupancy_pct_before")
    ocupacion_promedio_pct_despues: float = Field(alias="avg_occupancy_pct_after")
    rutas_debajo_65_pct_despues: int = Field(alias="routes_below_65_pct_after")
    puntualidad_otif_pct: float = Field(alias="otif_punctuality_pct")
    tasa_adopcion_pct: float = Field(alias="adoption_rate_pct")


class MetricasFinanzas(ModeloContrato):
    km_totales_evitados_diarios: float = Field(alias="total_km_avoided_daily")
    reduccion_km_vacio_pct: float = Field(alias="deadhead_km_reduction_pct")
    litros_diesel_ahorrados_mensuales: float = Field(alias="diesel_liters_saved_monthly")
    ahorro_marginal_combustible_mensual_mxn: float = Field(
        alias="marginal_fuel_savings_monthly_mxn",
    )
    cantidad_unidades_reducidas: int = Field(alias="units_reduced_count")
    ahorro_costo_total_mensual_mxn: float = Field(alias="total_cost_savings_monthly_mxn")
    reduccion_costo_directo_pct: float = Field(alias="direct_cost_reduction_pct")


class MetricasPersonas(ModeloContrato):
    cumplimiento_nom087_lft_pct: float = Field(alias="nom087_lft_compliance_pct")
    cumplimiento_radio_caminata_pct: float = Field(alias="walking_radius_compliance_pct")
    tiempo_promedio_a_bordo_minutos: float = Field(alias="avg_onboard_minutes")
    tiempo_maximo_a_bordo_minutos: int = Field(alias="max_onboard_minutes")


class MetricasPlanetaAsg(ModeloContrato):
    intensidad_carbono_antes_gco2e_pax_km: float = Field(
        alias="carbon_intensity_before_gco2e_pax_km",
    )
    intensidad_carbono_despues_gco2e_pax_km: float = Field(
        alias="carbon_intensity_after_gco2e_pax_km",
    )
    reduccion_intensidad_carbono_pct: float = Field(alias="carbon_intensity_reduction_pct")
    emisiones_evitadas_mensuales_kgco2e: float = Field(alias="avoided_emissions_monthly_kgco2e")
    emisiones_evitadas_anuales_tco2e: float = Field(alias="avoided_emissions_annual_tco2e")
    cantidad_rutas_candidatas_ev: int = Field(alias="ev_candidate_routes_count")
    deteccion_rutas_ev_pct: float = Field(alias="ev_candidate_detection_pct")
    ids_rutas_candidatas_ev: list[str] = Field(default_factory=list, alias="ev_candidate_route_ids")


class MetricasImpactoSocial(ModeloContrato):
    beneficiarios_atendidos: int = Field(alias="beneficiaries_served")
    km_donados_utilizados: float = Field(alias="donated_km_used")
    beneficiarios_por_km_donado: float = Field(alias="beneficiaries_per_donated_km")


class TableroImpacto(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    tipo_linea_base_comparativa: TipoLineaBaseComparativa = Field(alias="comparison_baseline_type")
    operacion: MetricasOperacion = Field(alias="operacion")
    finanzas: MetricasFinanzas = Field(alias="finanzas")
    personas: MetricasPersonas = Field(alias="personas")
    planeta_asg: MetricasPlanetaAsg = Field(alias="planeta_asg")
    impacto_social: MetricasImpactoSocial | None = Field(default=None, alias="impacto_social")


class RutaManifiestoExport(ModeloContrato):
    ruta_id: str = Field(alias="route_id")
    turno_id: str = Field(alias="shift_id")
    patio_id: str = Field(alias="depot_id")
    tipo_vehiculo: TipoVehiculo = Field(alias="vehicle_type")
    paradas: list[ParadaRuta] = Field(default_factory=list, alias="stops")


class ManifiestoRutasExport(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    aprobado_en: datetime = Field(alias="approved_at")
    version_plantilla: str = Field(alias="template_version")
    rutas: list[RutaManifiestoExport] = Field(default_factory=list, alias="routes")


class GeometriaGeoJson(ModeloContrato):
    tipo: Literal["Point", "LineString", "Polygon"] = Field(alias="type")
    coordenadas: list[Any] = Field(alias="coordinates")


class CaracteristicaGeoJson(ModeloContrato):
    tipo: Literal["Feature"] = Field(default="Feature", alias="type")
    geometria: GeometriaGeoJson = Field(alias="geometry")
    propiedades: dict[str, Any] = Field(default_factory=dict, alias="properties")


class ColeccionGeoJson(ModeloContrato):
    tipo: Literal["FeatureCollection"] = Field(default="FeatureCollection", alias="type")
    caracteristicas: list[CaracteristicaGeoJson] = Field(default_factory=list, alias="features")


class UnidadAsignadaPatio(ModeloContrato):
    tipo_vehiculo: TipoVehiculo = Field(alias="vehicle_type")
    cantidad: int = Field(alias="count")
    unidades_candidatas_ev: int = Field(alias="ev_candidate_units")


class ResumenPatioFlota(ModeloContrato):
    patio_id: str = Field(alias="depot_id")
    nombre_patio: str = Field(alias="depot_name")
    unidades_asignadas: list[UnidadAsignadaPatio] = Field(
        default_factory=list,
        alias="assigned_units",
    )


class ResumenFlotaExport(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    total_unidades: int = Field(alias="total_units")
    por_patio: list[ResumenPatioFlota] = Field(default_factory=list, alias="by_depot")


class SolicitudPublicarTaas(ModeloContrato):
    sistemas_destino: list[SistemaDestinoTaas] = Field(min_length=1, alias="target_systems")


class DespachoTaas(ModeloContrato):
    sistema_destino: SistemaDestinoTaas = Field(alias="target_system")
    estado: EstadoDespachoTaas = Field(alias="status")
    referencia_externa_id: str = Field(alias="external_reference_id")


class RespuestaPublicarTaas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    publicado_en: datetime = Field(alias="published_at")
    despachos: list[DespachoTaas] = Field(default_factory=list, alias="dispatches")


class RegistroAuditoria(ModeloContrato):
    bitacora_id: UUID = Field(alias="audit_log_id")
    escenario_id: UUID | None = Field(default=None, alias="scenario_id")
    marca_tiempo: datetime = Field(alias="timestamp")
    actor_id: str = Field(alias="actor_id")
    rol_actor: str = Field(alias="actor_role")
    tipo_evento: str = Field(alias="event_type")
    version_plantilla: str | None = Field(default=None, alias="template_version")
    libre_pii_verificado: bool = Field(alias="pii_free_verified")
    hash_payload_sha256: str = Field(alias="payload_hash_sha256")
    detalles: dict[str, Any] = Field(default_factory=dict, alias="details")


class KpisServicioTrl5(ModeloContrato):
    tasa_adopcion_rutas_pct: float = Field(alias="route_adoption_rate_pct")
    reduccion_promedio_km_vacio_pct: float = Field(alias="deadhead_reduction_avg_pct")
    ocupacion_promedio_pct: float = Field(alias="avg_occupancy_pct")
    cumplimiento_nom087_pct: float = Field(alias="nom087_compliance_pct")
    puntaje_estandarizacion_promedio: float = Field(alias="avg_standardization_score")
    precision_traduccion_reglas_ia_pct: float = Field(alias="ai_rule_translation_accuracy_pct")
    tasa_alucinacion_geoespacial_matematica_pct: float = Field(
        alias="geospatial_math_hallucination_rate_pct",
    )
    tiempo_promedio_computo_300pax_segundos: float = Field(
        alias="avg_replanning_compute_seconds_300pax",
    )
    trazabilidad_auditoria_arco_pct: float = Field(alias="arco_audit_traceability_pct")
