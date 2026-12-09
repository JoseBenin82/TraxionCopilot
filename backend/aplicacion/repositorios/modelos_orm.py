from datetime import datetime
from typing import Any
from uuid import UUID

from geoalchemy2 import Geometry
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class BaseOrm(DeclarativeBase):
    pass


class TablaEscenario(BaseOrm):
    __tablename__ = "escenarios"

    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    nombre_cliente: Mapped[str] = mapped_column(String(200), nullable=False)
    region: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    estado: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    plantilla_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    version_plantilla: Mapped[str | None] = mapped_column(String(40), nullable=True)
    total_pasajeros: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    nombre_destino: Mapped[str] = mapped_column(String(200), nullable=False)
    geometria_destino: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    reglas_blandas_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    cumple_nom087: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    creado_por: Mapped[str] = mapped_column(String(120), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TablaPasajeroAnonimizado(BaseOrm):
    __tablename__ = "pasajeros_anonimizados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    token_pasajero: Mapped[str] = mapped_column(String(40), nullable=False)
    turno_id: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    latitud_nodo: Mapped[float] = mapped_column(Float, nullable=False)
    longitud_nodo: Mapped[float] = mapped_column(Float, nullable=False)
    geometria_nodo: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326),
        nullable=False,
    )


class TablaErrorDemanda(BaseOrm):
    __tablename__ = "errores_demanda"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    numero_fila: Mapped[int] = mapped_column(Integer, nullable=False)
    motivo: Mapped[str] = mapped_column(String(300), nullable=False)
    contenido_sanitizado: Mapped[str] = mapped_column(Text, nullable=False)


class TablaPlantillaEstandar(BaseOrm):
    __tablename__ = "plantillas_estandar"

    plantilla_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    tipo_perfil: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    actualizada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TablaExcepcionPlantilla(BaseOrm):
    __tablename__ = "excepciones_plantilla"

    excepcion_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaAuditoriaAsIs(BaseOrm):
    __tablename__ = "auditorias_as_is"

    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaReglaEscenario(BaseOrm):
    __tablename__ = "reglas_escenario"

    regla_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaRutaOptimizada(BaseOrm):
    __tablename__ = "rutas_optimizadas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    ruta_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    turno_id: Mapped[str] = mapped_column(String(60), nullable=False)
    candidata_ev: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaExplicacionRuta(BaseOrm):
    __tablename__ = "explicaciones_ruta"

    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaBitacoraAuditoria(BaseOrm):
    __tablename__ = "bitacora_auditoria"

    bitacora_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    escenario_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        index=True,
    )
    tipo_evento: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    marca_tiempo: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    datos_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class TablaComputoOptimizacion(BaseOrm):
    __tablename__ = "computos_optimizacion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    escenario_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    cantidad_pasajeros: Mapped[int] = mapped_column(Integer, nullable=False)
    tiempo_computo_segundos: Mapped[float] = mapped_column(Float, nullable=False)
    marca_tiempo: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
