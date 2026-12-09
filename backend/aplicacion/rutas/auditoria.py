from uuid import UUID

from fastapi import APIRouter, Depends, Request

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.errores import ErrorValidacionEntrada
from aplicacion.esquemas.auditoria_as_is import ResultadoAuditoriaAsIs, SolicitudAuditoriaAsIs
from aplicacion.seguridad.autenticacion import (
    UsuarioAutenticado,
    VerificadorRol,
    obtener_usuario_actual,
)

enrutador_auditoria = APIRouter(tags=["Auditoria As-Is (CU-03)"])

ROLES_AUDITORIA = VerificadorRol(
    (
        RolUsuario.PLANEADOR,
        RolUsuario.SUPERVISOR,
        RolUsuario.ADMIN_TAAS,
        RolUsuario.FUNDACION_TRAXION,
    ),
)


@enrutador_auditoria.post(
    "/scenarios/{scenario_id}/audit-as-is",
    response_model=ResultadoAuditoriaAsIs,
    response_model_by_alias=True,
    summary="Auditar rutas operativas manuales actuales (As-Is)",
)
async def auditar_rutas_as_is(
    scenario_id: UUID,
    solicitud_http: Request,
    _usuario: UsuarioAutenticado = Depends(ROLES_AUDITORIA),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> ResultadoAuditoriaAsIs:
    tipo_contenido = (solicitud_http.headers.get("content-type") or "").lower()
    if "multipart/form-data" in tipo_contenido:
        formulario = await solicitud_http.form()
        archivo = formulario.get("file")
        if archivo is None or not hasattr(archivo, "read"):
            raise ErrorValidacionEntrada("Se requiere el campo 'file' con archivo CSV o JSON.")
        contenido = await archivo.read()
        nombre = getattr(archivo, "filename", "rutas_as_is.json") or "rutas_as_is.json"
        solicitud = contenedor.servicio_auditoria.parsear_archivo_rutas_as_is(nombre, contenido)
    else:
        try:
            cuerpo = await solicitud_http.json()
            solicitud = SolicitudAuditoriaAsIs.model_validate(cuerpo)
        except Exception as error_cuerpo:
            raise ErrorValidacionEntrada(
                "Cuerpo JSON invalido para auditoria As-Is.",
            ) from error_cuerpo
    return contenedor.servicio_auditoria.auditar_rutas(scenario_id, solicitud)


@enrutador_auditoria.get(
    "/scenarios/{scenario_id}/audit-as-is",
    response_model=ResultadoAuditoriaAsIs,
    response_model_by_alias=True,
    summary="Consultar resultado de la auditoria As-Is del escenario",
)
def obtener_auditoria_as_is(
    scenario_id: UUID,
    _usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> ResultadoAuditoriaAsIs:
    return contenedor.servicio_auditoria.obtener_auditoria(scenario_id)
