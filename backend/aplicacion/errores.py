from typing import Any


class ErrorDominio(Exception):
    def __init__(
        self,
        codigo: str,
        mensaje: str,
        estado_http: int = 400,
        detalles: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.estado_http = estado_http
        self.detalles = detalles


class ErrorNoEncontrado(ErrorDominio):
    def __init__(self, mensaje: str, codigo: str = "RECURSO_NO_ENCONTRADO") -> None:
        super().__init__(codigo=codigo, mensaje=mensaje, estado_http=404)


class ErrorConflicto(ErrorDominio):
    def __init__(
        self,
        mensaje: str,
        codigo: str = "CONFLICTO_REGLA_NEGOCIO",
        detalles: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(codigo=codigo, mensaje=mensaje, estado_http=409, detalles=detalles)


class ErrorAutorizacion(ErrorDominio):
    def __init__(self, mensaje: str = "Token JWT ausente o invalido.") -> None:
        super().__init__(codigo="NO_AUTORIZADO", mensaje=mensaje, estado_http=401)


class ErrorPermiso(ErrorDominio):
    def __init__(
        self,
        mensaje: str = "El rol RBAC del usuario no tiene permisos para esta operacion.",
    ) -> None:
        super().__init__(codigo="ACCESO_DENEGADO", mensaje=mensaje, estado_http=403)


class ErrorValidacionEntrada(ErrorDominio):
    def __init__(
        self,
        mensaje: str,
        codigo: str = "VALIDACION_INVALIDA",
        estado_http: int = 400,
        detalles: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            codigo=codigo,
            mensaje=mensaje,
            estado_http=estado_http,
            detalles=detalles,
        )


class ErrorInfactibilidad(ErrorDominio):
    def __init__(
        self,
        codigo: str,
        mensaje: str,
        restriccion_causante: str,
        acciones_sugeridas: list[str],
    ) -> None:
        super().__init__(codigo=codigo, mensaje=mensaje, estado_http=409)
        self.restriccion_causante = restriccion_causante
        self.acciones_sugeridas = acciones_sugeridas
