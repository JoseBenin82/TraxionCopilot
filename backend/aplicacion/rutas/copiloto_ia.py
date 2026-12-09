from uuid import UUID

from fastapi import APIRouter, Depends

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.esquemas.reglas_ia import (
    ReglaParseada,
    RespuestaExplicarRutas,
    RespuestaParsearReglas,
    SolicitudExplicarRutas,
    SolicitudParsearReglas,
)
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_copiloto_ia = APIRouter(tags=["Copiloto IA (CU-04 y CU-06)"])

ROLES_COPILOTO = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.FUNDACION_TRAXION,
    ),
)


@enrutador_copiloto_ia.post(
    "/parse-rules",
    response_model=RespuestaParsearReglas,
    response_model_by_alias=True,
    summary="Traducir regla operativa en lenguaje natural a JSON validado (Gate 2)",
)
def parsear_reglas_ia(
    solicitud: SolicitudParsearReglas,
    usuario: UsuarioAutenticado = Depends(ROLES_COPILOTO),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaParsearReglas:
    return contenedor.servicio_reglas_ia.parsear_reglas_lenguaje_natural(solicitud, usuario)


@enrutador_copiloto_ia.get(
    "/scenarios/{scenario_id}/rules",
    response_model=list[ReglaParseada],
    response_model_by_alias=True,
    summary="Listar reglas personalizadas activas en el escenario",
)
def listar_reglas_escenario(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> list[ReglaParseada]:
    return contenedor.servicio_reglas_ia.listar_reglas_escenario(scenario_id)


@enrutador_copiloto_ia.post(
    "/scenarios/{scenario_id}/rules/{rule_id}/confirm",
    response_model=ReglaParseada,
    response_model_by_alias=True,
    summary="Confirmar e incorporar regla traducida por el Copiloto IA al solver",
)
def confirmar_regla_parseada(
    scenario_id: UUID,
    rule_id: str,
    usuario: UsuarioAutenticado = Depends(ROLES_COPILOTO),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> ReglaParseada:
    return contenedor.servicio_reglas_ia.confirmar_regla(scenario_id, rule_id, usuario)


@enrutador_copiloto_ia.post(
    "/explain-route",
    response_model=RespuestaExplicarRutas,
    response_model_by_alias=True,
    summary="Generar explicacion en lenguaje natural de las rutas optimizadas (Sin PII)",
)
def explicar_rutas(
    solicitud: SolicitudExplicarRutas,
    usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaExplicarRutas:
    return contenedor.servicio_decisiones.explicar_rutas_escenario(solicitud, usuario)
