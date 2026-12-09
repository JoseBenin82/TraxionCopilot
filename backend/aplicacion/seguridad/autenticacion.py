from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import RolUsuario
from aplicacion.errores import ErrorAutorizacion, ErrorPermiso

esquema_portador_http = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class UsuarioAutenticado:
    actor_id: str
    rol: RolUsuario
    nombre_mostrar: str


class GestorJwt:
    def __init__(self, configuracion: ConfiguracionAplicacion) -> None:
        self._secreto = configuracion.secreto_jwt
        self._algoritmo = configuracion.algoritmo_jwt
        self._expiracion_minutos = configuracion.expiracion_jwt_minutos

    def emitir_token(self, usuario: UsuarioAutenticado) -> tuple[str, int]:
        ahora = datetime.now(UTC)
        expiracion = ahora + timedelta(minutes=self._expiracion_minutos)
        carga = {
            "sub": usuario.actor_id,
            "role": usuario.rol.value,
            "name": usuario.nombre_mostrar,
            "iat": int(ahora.timestamp()),
            "exp": int(expiracion.timestamp()),
        }
        token = jwt.encode(carga, self._secreto, algorithm=self._algoritmo)
        return (token, self._expiracion_minutos * 60)

    def verificar_token(self, token: str) -> UsuarioAutenticado:
        try:
            datos = jwt.decode(token, self._secreto, algorithms=[self._algoritmo])
        except jwt.PyJWTError as error_jwt:
            raise ErrorAutorizacion("Token JWT invalido o expirado.") from error_jwt
        actor_id = str(datos.get("sub", "")).strip()
        rol_texto = str(datos.get("role", "")).strip()
        nombre_mostrar = str(datos.get("name", actor_id)).strip() or actor_id
        if not actor_id or not rol_texto:
            raise ErrorAutorizacion("El token JWT no contiene identidad o rol validos.")
        try:
            rol = RolUsuario(rol_texto)
        except ValueError as error_rol:
            raise ErrorAutorizacion("El rol especificado en el token no es valido.") from error_rol
        return UsuarioAutenticado(actor_id=actor_id, rol=rol, nombre_mostrar=nombre_mostrar)


def obtener_usuario_actual(
    solicitud: Request,
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema_portador_http),
) -> UsuarioAutenticado:
    if credenciales is None or not credenciales.credentials:
        raise ErrorAutorizacion("Se requiere encabezado Authorization con esquema Bearer.")
    gestor: GestorJwt = solicitud.app.state.contenedor.gestor_jwt
    return gestor.verificar_token(credenciales.credentials)


class VerificadorRol:
    def __init__(self, roles_permitidos: tuple[RolUsuario, ...]) -> None:
        self._roles_permitidos = roles_permitidos

    def __call__(
        self,
        usuario: UsuarioAutenticado = Depends(obtener_usuario_actual),
    ) -> UsuarioAutenticado:
        if usuario.rol not in self._roles_permitidos:
            raise ErrorPermiso(
                f"El rol {usuario.rol.value} no cuenta con permisos para esta operacion.",
            )
        return usuario
