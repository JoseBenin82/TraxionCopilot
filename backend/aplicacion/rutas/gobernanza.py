from uuid import UUID

from fastapi import APIRouter, Depends, Query

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.esquemas.impacto_exportacion import KpisServicioTrl5, RegistroAuditoria
from aplicacion.seguridad.autenticacion import UsuarioAutenticado, obtener_usuario_actual

enrutador_gobernanza = APIRouter(tags=["Gobernanza y KPIs TRL 5"])


@enrutador_gobernanza.get(
    "/audit-logs",
    response_model=list[RegistroAuditoria],
    response_model_by_alias=True,
    summary="Consultar bitacora auditable de decisiones IA y Human-in-the-Loop",
)
def listar_bitacora_auditoria(
    escenario_id: UUID | None = Query(default=None, alias="scenario_id"),
    tipo_evento: str | None = Query(default=None, alias="event_type"),
    limite: int = Query(default=50, ge=1, le=200, alias="limit"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> list[RegistroAuditoria]:
    return contenedor.servicio_gobernanza.listar_bitacora(
        escenario_id=escenario_id,
        tipo_evento=tipo_evento,
        limite=limite,
    )


@enrutador_gobernanza.get(
    "/kpis/service",
    response_model=KpisServicioTrl5,
    response_model_by_alias=True,
    summary="Consultar KPIs agregados del servicio (Validacion TRL 5)",
)
def obtener_kpis_servicio(
    region: str | None = Query(default=None, alias="region"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> KpisServicioTrl5:
    return contenedor.servicio_gobernanza.calcular_kpis_servicio(region=region)
