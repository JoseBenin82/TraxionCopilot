from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.esquemas.escenarios import EscenarioRespuesta
from aplicacion.esquemas.optimizacion import (
    PlanRuta,
    RespuestaAjusteManualParadas,
    RespuestaDecisionRuta,
    RespuestaOptimizarRutas,
    SolicitudAjusteManualParadas,
    SolicitudAprobarEscenario,
    SolicitudDecisionRuta,
    SolicitudOptimizarRutas,
)
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_optimizacion = APIRouter(tags=["Optimizacion Determinista y NOM-087 (CU-05 y CU-09)"])

ROLES_PLANEACION = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.FUNDACION_TRAXION,
    ),
)


@enrutador_optimizacion.post(
    "/optimize-routes",
    response_model=RespuestaOptimizarRutas,
    response_model_by_alias=True,
    summary="Ejecutar optimizacion determinista CVRPTW + Validador NOM-087 (Gate 3)",
)
def optimizar_rutas(
    solicitud: SolicitudOptimizarRutas,
    usuario: UsuarioAutenticado = Depends(ROLES_PLANEACION),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaOptimizarRutas:
    return contenedor.servicio_optimizacion.optimizar_escenario(solicitud, usuario)


@enrutador_optimizacion.get(
    "/scenarios/{scenario_id}/routes",
    response_model=list[PlanRuta],
    response_model_by_alias=True,
    summary="Listar rutas optimizadas del escenario",
)
def listar_rutas_escenario(
    scenario_id: UUID,
    turno_id: str | None = Query(default=None, alias="shift"),
    solo_candidatas_ev: bool | None = Query(default=None, alias="ev_candidate_only"),
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> list[PlanRuta]:
    return contenedor.servicio_optimizacion.listar_rutas(
        escenario_id=scenario_id,
        turno_id=turno_id,
        solo_candidatas_ev=solo_candidatas_ev,
    )


@enrutador_optimizacion.get(
    "/scenarios/{scenario_id}/routes/{route_id}",
    response_model=PlanRuta,
    response_model_by_alias=True,
    summary="Obtener detalle completo de una ruta optimizada",
)
def obtener_detalle_ruta(
    scenario_id: UUID,
    route_id: str,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> PlanRuta:
    return contenedor.servicio_optimizacion.obtener_ruta(scenario_id, route_id)


@enrutador_optimizacion.patch(
    "/scenarios/{scenario_id}/routes/{route_id}/stops",
    response_model=RespuestaAjusteManualParadas,
    response_model_by_alias=True,
    tags=["Aprobacion Human-in-the-Loop (CU-06)"],
    summary="Ajustar manualmente paradas en el mapa y revalidar reglas en tiempo real",
)
def ajustar_paradas_ruta(
    scenario_id: UUID,
    route_id: str,
    solicitud: SolicitudAjusteManualParadas,
    usuario: UsuarioAutenticado = Depends(ROLES_PLANEACION),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaAjusteManualParadas:
    return contenedor.servicio_decisiones.ajustar_paradas_manualmente(
        escenario_id=scenario_id,
        ruta_id=route_id,
        solicitud=solicitud,
        usuario=usuario,
    )


@enrutador_optimizacion.post(
    "/scenarios/{scenario_id}/routes/{route_id}/decision",
    response_model=RespuestaDecisionRuta,
    response_model_by_alias=True,
    tags=["Aprobacion Human-in-the-Loop (CU-06)"],
    summary="Registrar decision humana sobre una ruta (Aprobar / Ajustar / Rechazar + Motivo)",
)
def registrar_decision_ruta(
    scenario_id: UUID,
    route_id: str,
    solicitud: SolicitudDecisionRuta,
    usuario: UsuarioAutenticado = Depends(ROLES_PLANEACION),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaDecisionRuta:
    return contenedor.servicio_decisiones.registrar_decision_ruta(
        escenario_id=scenario_id,
        ruta_id=route_id,
        solicitud=solicitud,
        usuario=usuario,
    )


@enrutador_optimizacion.post(
    "/scenarios/{scenario_id}/approve",
    response_model=EscenarioRespuesta,
    response_model_by_alias=True,
    tags=["Aprobacion Human-in-the-Loop (CU-06)"],
    summary="Aprobar formalmente el escenario completo para liberacion operativa (Gate 4)",
)
def aprobar_escenario(
    scenario_id: UUID,
    solicitud: SolicitudAprobarEscenario | None = Body(default=None),
    usuario: UsuarioAutenticado = Depends(ROLES_PLANEACION),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> EscenarioRespuesta:
    return contenedor.servicio_decisiones.aprobar_escenario(
        escenario_id=scenario_id,
        solicitud=solicitud,
        usuario=usuario,
    )
