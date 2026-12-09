from datetime import datetime
from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import (
    CodigoInfactibilidad,
    EstadoAprobacionRuta,
    ModoObjetivo,
    MotivoRechazoRuta,
    ProveedorCartografia,
    TipoVehiculo,
)
from aplicacion.esquemas.auditoria_as_is import HallazgoAuditoria
from aplicacion.esquemas.base import ModeloContrato
from aplicacion.esquemas.sistema import PuntoGeografico


class PresupuestoCausaSocial(ModeloContrato):
    maximo_unidades_donadas: int | None = Field(default=None, ge=1, alias="max_donated_units")
    maximo_km_donados: float | None = Field(default=None, ge=1.0, alias="max_donated_km")


class SolicitudOptimizarRutas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    proveedor_cartografia: ProveedorCartografia = Field(
        default=ProveedorCartografia.OSRM,
        alias="cartography_provider",
    )
    usar_trafico_historico: bool = Field(default=True, alias="use_historical_traffic")
    presupuesto_causa_social: PresupuestoCausaSocial | None = Field(
        default=None,
        alias="social_cause_budget",
    )


class ParadaRuta(ModeloContrato):
    parada_id: str = Field(alias="stop_id")
    secuencia: int = Field(ge=1, alias="sequence")
    nombre: str = Field(alias="name")
    ubicacion: PuntoGeografico = Field(alias="location")
    radio_geocerca_metros: float = Field(default=50.0, alias="geofence_radius_meters")
    hora_llegada_programada: str = Field(alias="scheduled_arrival_time")
    cantidad_pasajeros_abordando: int = Field(ge=0, alias="boarding_passengers_count")
    tokens_pasajeros: list[str] = Field(default_factory=list, alias="passenger_tokens")
    caminata_maxima_pasajero_m: float = Field(default=0.0, alias="max_passenger_walking_m")
    caminata_promedio_pasajero_m: float = Field(default=0.0, alias="avg_passenger_walking_m")


class ValidacionNom087(ModeloContrato):
    cumple: bool = Field(alias="compliant")
    minutos_conduccion_continua: int = Field(ge=0, alias="continuous_driving_minutes")
    descanso_requerido_programado: bool = Field(alias="required_rest_scheduled")
    requiere_relevo_operador: bool = Field(default=False, alias="operator_relay_required")


class PlanRuta(ModeloContrato):
    ruta_id: str = Field(alias="route_id")
    escenario_id: UUID = Field(alias="scenario_id")
    turno_id: str = Field(alias="shift_id")
    patio_id: str = Field(alias="depot_id")
    tipo_vehiculo: TipoVehiculo = Field(alias="vehicle_type")
    capacidad_vehiculo: int = Field(ge=1, alias="vehicle_capacity")
    pasajeros_asignados: int = Field(ge=0, alias="assigned_passengers")
    ocupacion_pct: float = Field(alias="occupancy_pct")
    km_totales: float = Field(alias="total_km")
    km_vacio: float = Field(alias="deadhead_km")
    duracion_estimada_minutos: int = Field(ge=0, alias="estimated_duration_minutes")
    tiempo_maximo_pasajero_a_bordo_minutos: int = Field(
        default=0,
        ge=0,
        alias="max_passenger_onboard_minutes",
    )
    hora_eta_destino: str = Field(alias="eta_destination_time")
    holgura_llegada_lograda_minutos: int = Field(alias="arrival_buffer_achieved_minutes")
    puntaje_estandarizacion: float = Field(ge=0.0, le=100.0, alias="standardization_score")
    validacion_nom087: ValidacionNom087 = Field(alias="nom087_validation")
    candidata_ev: bool = Field(alias="ev_candidate")
    motivo_candidata_ev: str | None = Field(default=None, alias="ev_candidate_reason")
    intensidad_carbono_gco2e_pax_km: float = Field(alias="carbon_intensity_gco2e_pax_km")
    litros_diesel_estimados: float = Field(alias="estimated_diesel_liters")
    estado_aprobacion: EstadoAprobacionRuta = Field(alias="approval_status")
    motivo_rechazo: MotivoRechazoRuta | None = Field(default=None, alias="rejection_reason")
    polilinea_geometria: str = Field(alias="geometry_polyline")
    paradas: list[ParadaRuta] = Field(default_factory=list, alias="stops")


class RespuestaOptimizarRutas(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    modo_objetivo: ModoObjetivo = Field(alias="objective_mode")
    tiempo_computo_segundos: float = Field(alias="compute_time_seconds")
    fuente_determinista: str = Field(alias="deterministic_source")
    cumplimiento_nom087_pct: float = Field(alias="nom087_compliance_pct")
    puntaje_estandarizacion_promedio: float = Field(alias="avg_standardization_score")
    rutas: list[PlanRuta] = Field(default_factory=list, alias="routes")


class RespuestaErrorInfactibilidad(ModeloContrato):
    codigo: CodigoInfactibilidad = Field(alias="code")
    mensaje: str = Field(alias="message")
    restriccion_causante: str = Field(alias="root_cause_constraint")
    acciones_sugeridas: list[str] = Field(alias="suggested_actions")


class ParadaAjusteManual(ModeloContrato):
    parada_id: str = Field(min_length=1, alias="stop_id")
    secuencia: int = Field(ge=1, alias="sequence")
    nombre: str | None = Field(default=None, alias="name")
    ubicacion: PuntoGeografico = Field(alias="location")


class SolicitudAjusteManualParadas(ModeloContrato):
    paradas: list[ParadaAjusteManual] = Field(min_length=1, alias="stops")


class RespuestaAjusteManualParadas(ModeloContrato):
    ruta: PlanRuta = Field(alias="route")
    advertencias: list[HallazgoAuditoria] = Field(default_factory=list, alias="warnings")


class SolicitudDecisionRuta(ModeloContrato):
    decision: EstadoAprobacionRuta = Field(alias="decision")
    motivo_rechazo: MotivoRechazoRuta | None = Field(default=None, alias="rejection_reason")
    notas: str | None = Field(default=None, max_length=500, alias="notes")


class RespuestaDecisionRuta(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    ruta_id: str = Field(alias="route_id")
    decision: EstadoAprobacionRuta = Field(alias="decision")
    motivo_rechazo: MotivoRechazoRuta | None = Field(default=None, alias="rejection_reason")
    bitacora_id: UUID = Field(alias="audit_log_id")
    tasa_adopcion_escenario_pct: float = Field(alias="scenario_adoption_rate_pct")
    decidido_por: str = Field(alias="decided_by")
    decidido_en: datetime = Field(alias="decided_at")


class SolicitudAprobarEscenario(ModeloContrato):
    comentarios: str | None = Field(default=None, max_length=500, alias="comments")
