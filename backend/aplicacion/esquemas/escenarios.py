from datetime import datetime
from uuid import UUID

from pydantic import Field

from aplicacion.dominio.enumeraciones import EstadoEscenario, TipoVehiculo
from aplicacion.esquemas.base import ModeloContrato
from aplicacion.esquemas.sistema import PuntoGeografico


class DisponibilidadFlota(ModeloContrato):
    tipo_vehiculo: TipoVehiculo = Field(alias="vehicle_type")
    capacidad: int = Field(ge=1, le=80, alias="capacity")
    cantidad: int = Field(ge=1, alias="count")
    es_electrico: bool = Field(default=False, alias="is_electric")


class PatioBase(ModeloContrato):
    patio_id: str = Field(min_length=1, alias="depot_id")
    nombre: str = Field(min_length=1, alias="name")
    ubicacion: PuntoGeografico = Field(alias="location")
    flota_disponible: list[DisponibilidadFlota] = Field(min_length=1, alias="available_fleet")


class DefinicionTurno(ModeloContrato):
    turno_id: str = Field(min_length=1, alias="shift_id")
    nombre: str = Field(min_length=1, alias="name")
    hora_llegada: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$", alias="arrival_time")


class SolicitudCrearEscenario(ModeloContrato):
    nombre: str = Field(min_length=2, max_length=200, alias="name")
    nombre_cliente: str = Field(min_length=2, max_length=200, alias="client_name")
    region: str = Field(min_length=2, max_length=80, alias="region")
    nombre_destino: str = Field(min_length=2, max_length=200, alias="destination_name")
    ubicacion_destino: PuntoGeografico = Field(alias="destination_location")
    turnos: list[DefinicionTurno] = Field(min_length=1, alias="shifts")
    patios: list[PatioBase] = Field(min_length=1, alias="depots")


class EscenarioRespuesta(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    nombre: str = Field(alias="name")
    nombre_cliente: str = Field(alias="client_name")
    region: str = Field(alias="region")
    estado: EstadoEscenario = Field(alias="status")
    plantilla_id: str | None = Field(default=None, alias="template_id")
    version_plantilla: str | None = Field(default=None, alias="template_version")
    total_pasajeros: int = Field(default=0, alias="total_passengers")
    nombre_destino: str = Field(alias="destination_name")
    ubicacion_destino: PuntoGeografico = Field(alias="destination_location")
    turnos: list[DefinicionTurno] = Field(alias="shifts")
    patios: list[PatioBase] = Field(alias="depots")
    cumple_nom087: bool = Field(default=True, alias="nom087_compliant")
    creado_por: str = Field(alias="created_by")
    creado_en: datetime = Field(alias="created_at")
    actualizado_en: datetime = Field(alias="updated_at")


class ListaEscenariosRespuesta(ModeloContrato):
    total: int = Field(alias="total")
    elementos: list[EscenarioRespuesta] = Field(alias="items")


class CumplimientoPrivacidad(ModeloContrato):
    cumple_arco: bool = Field(alias="arco_compliant")
    ids_tokenizados: bool = Field(alias="tokenized_ids_assigned")
    proyectado_nodo_vial: bool = Field(alias="snapped_to_road_node")


class DemandaPorTurno(ModeloContrato):
    turno_id: str = Field(alias="shift_id")
    cantidad_pasajeros: int = Field(alias="passenger_count")


class PuntoMapaCalor(ModeloContrato):
    token_pasajero: str = Field(alias="token_pasajero")
    turno_id: str = Field(alias="shift_id")
    ubicacion_nodo: PuntoGeografico = Field(alias="node_location")


class RespuestaIngestaDemanda(ModeloContrato):
    escenario_id: UUID = Field(alias="scenario_id")
    total_filas_recibidas: int = Field(alias="total_rows_received")
    pasajeros_validos_ingestados: int = Field(alias="valid_passengers_ingested")
    filas_invalidas_aisladas: int = Field(alias="invalid_rows_isolated")
    url_reporte_errores: str | None = Field(default=None, alias="error_report_url")
    columnas_pii_eliminadas: list[str] = Field(alias="pii_columns_dropped")
    cumplimiento_privacidad: CumplimientoPrivacidad = Field(alias="privacy_compliance")
    demanda_por_turno: list[DemandaPorTurno] = Field(alias="demand_by_shift")
    puntos_mapa_calor: list[PuntoMapaCalor] = Field(alias="heatmap_points")
