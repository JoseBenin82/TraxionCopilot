from fastapi import APIRouter, Depends

from aplicacion.dependencias import ContenedorServicios, obtener_contenedor
from aplicacion.errores import ErrorPermiso
from aplicacion.esquemas.sistema import RespuestaTokenAuth, SolicitudTokenAuth
from aplicacion.seguridad.autenticacion import UsuarioAutenticado

enrutador_autenticacion = APIRouter(tags=["Sistema"])


@enrutador_autenticacion.post(
    "/auth/token",
    response_model=RespuestaTokenAuth,
    response_model_by_alias=True,
    summary="Emitir token JWT firmado para pruebas de roles RBAC en MVP",
)
def emitir_token_demo(
    solicitud: SolicitudTokenAuth,
    contenedor: ContenedorServicios = Depends(obtener_contenedor),
) -> RespuestaTokenAuth:
    if not contenedor.configuracion.habilitar_auth_demo:
        raise ErrorPermiso("La emision local de tokens demo esta deshabilitada por entorno.")
    nombre_mostrar = solicitud.nombre_mostrar or f"{solicitud.rol.value} ({solicitud.usuario_id})"
    usuario = UsuarioAutenticado(
        actor_id=solicitud.usuario_id,
        rol=solicitud.rol,
        nombre_mostrar=nombre_mostrar,
    )
    token, expira_en = contenedor.gestor_jwt.emitir_token(usuario)
    return RespuestaTokenAuth(
        token_acceso=token,
        tipo_token="bearer",
        expira_en_segundos=expira_en,
        usuario_id=usuario.actor_id,
        rol=usuario.rol,
        nombre_mostrar=usuario.nombre_mostrar,
    )
