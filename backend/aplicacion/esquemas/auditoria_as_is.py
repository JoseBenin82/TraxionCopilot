from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import ReglaInfringida, SeveridadHallazgo, TipoVehiculo
from aplicacion.esquemas.base import ModeloContrato
from aplicacion.esquemas.sistema import PuntoGeografico


class ParadaAsIs(ModeloContrato):
    secuencia: int = Field(ge=1, alias="sequence")
    nombre: str = Field(default="Parada manual", alias="name")
    ubicacion: PuntoGeografico = Field(alias="location")
    pasajeros_asignados: int = Field(ge=0, alias="assigned_passengers")
    distancia_maxima_caminata_m: float | None = Field(default=None, alias="max_walking_distance_m")


class RutaAsIs(ModeloContrato):
    codigo_ruta: str = Field(min_length=1, alias="route_code")
    turno_id: str = Field(min_length=1, alias="shift_id")
    tipo_vehiculo: TipoVehiculo = Field(alias="vehicle_type")
    capacidad_vehiculo: int = Field(ge=1, alias="vehicle_capacity")
    patio_id: str | None = Field(default=None, alias="depot_id")
    hora_salida_planeada: str | None = Field(default=None, alias="planned_departure_time")
    paradas: list[ParadaAsIs] = Field(min_length=1, alias="stops")


class SolicitudAuditoriaAsIs(ModeloContrato):
    rutas: list[RutaAsIs] = Field(min_length=1, alias="routes")


class HallazgoAuditoria(ModeloContrato):
    codigo_ruta: str = Field(alias="route_code")
    severidad: SeveridadHallazgo = Field(alias="severity")
    regla_infringida: ReglaInfringida = Field(alias="rule_violated")
    mensaje: str = Field(alias="message")
    ubicacion: PuntoGeografico | None = Field(default=None, alias="location")


class ResultadoAuditoriaAsIs(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    puntaje_estandarizacion: float = Field(ge=0.0, le=100.0, alias="standardization_score")
    total_rutas: int = Field(alias="total_routes")
    km_totales: float = Field(alias="total_km")
    km_vacio: float = Field(alias="deadhead_km")
    ocupacion_promedio_pct: float = Field(alias="avg_occupancy_pct")
    rutas_debajo_65_pct: int = Field(alias="routes_below_65_pct")
    cumplimiento_radio_caminata_pct: float = Field(alias="walking_radius_compliance_pct")
    puntualidad_otif_pct: float = Field(alias="otif_punctuality_pct")
    cumplimiento_nom087_pct: float = Field(alias="nom087_compliance_pct")
    costo_diario_estimado_mxn: float = Field(alias="estimated_daily_cost_mxn")
    litros_diesel_estimados: float = Field(alias="estimated_diesel_liters")
    intensidad_carbono_gco2e_pax_km: float = Field(alias="carbon_intensity_gco2e_pax_km")
    hallazgos: list[HallazgoAuditoria] = Field(default_factory=list, alias="findings")
