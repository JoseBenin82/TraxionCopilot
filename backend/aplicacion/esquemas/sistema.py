from datetime import datetime
from typing import Any

from pydantic import Field

from aplicacion.dominio.enumeraciones import EstadoComponente, EstadoSalud, RolUsuario
from aplicacion.esquemas.base import ModeloContrato


class PuntoGeografico(ModeloContrato):
    latitud: float = Field(alias="lat", ge=-90.0, le=90.0)
    longitud: float = Field(alias="lon", ge=-180.0, le=180.0)


class RespuestaError(ModeloContrato):
    codigo: str = Field(alias="code")
    mensaje: str = Field(alias="message")
    detalles: dict[str, Any] | None = Field(default=None, alias="details")


class ComponentesSalud(ModeloContrato):
    base_datos_postgis: EstadoComponente = Field(alias="database_postgis")
    motor_cartografia: EstadoComponente = Field(alias="cartography_engine")
    solver_ortools: EstadoComponente = Field(alias="solver_ortools")
    copiloto_llm_cero_retencion: EstadoComponente = Field(alias="llm_copilot_zero_retention")


class RespuestaSalud(ModeloContrato):
    estado: EstadoSalud = Field(alias="status")
    version: str = Field(alias="version")
    marca_tiempo: datetime = Field(alias="timestamp")
    componentes: ComponentesSalud = Field(alias="components")


class SolicitudTokenAuth(ModeloContrato):
    usuario_id: str = Field(min_length=2, max_length=80, alias="actor_id")
    rol: RolUsuario = Field(alias="role")
    nombre_mostrar: str | None = Field(default=None, max_length=120, alias="display_name")


class RespuestaTokenAuth(ModeloContrato):
    token_acceso: str = Field(alias="access_token")
    tipo_token: str = Field(default="bearer", alias="token_type")
    expira_en_segundos: int = Field(alias="expires_in")
    usuario_id: str = Field(alias="actor_id")
    rol: RolUsuario = Field(alias="role")
    nombre_mostrar: str = Field(alias="display_name")
