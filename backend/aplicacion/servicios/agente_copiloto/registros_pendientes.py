import re
from collections.abc import Collection
from operator import attrgetter

from aplicacion.esquemas.agente_copiloto import RegistroPendiente
from aplicacion.repositorios.interfaz import FilaErrorDemanda
from aplicacion.servicios.agente_copiloto.catalogo_colonias import buscar_colonia

PATRON_CAMPO_SANITIZADO = re.compile(r"(\w+)=([^,]*)")


def extraer_campos_sanitizados(contenido_sanitizado: str) -> dict[str, str]:
    return {
        clave: valor.strip()
        for clave, valor in PATRON_CAMPO_SANITIZADO.findall(contenido_sanitizado)
    }


def _resolver_turno(turno_crudo: str, turnos_validos: Collection[str]) -> str | None:
    turnos_por_clave = {turno.upper(): turno for turno in turnos_validos}
    return turnos_por_clave.get(turno_crudo.upper())


def _construir_registro_pendiente(
    error: FilaErrorDemanda,
    turnos_validos: Collection[str],
) -> RegistroPendiente:
    campos = extraer_campos_sanitizados(error.contenido_sanitizado)
    colonia = buscar_colonia(campos.get("colonia"))
    return RegistroPendiente(
        numero_fila=error.numero_fila,
        motivo=error.motivo,
        turno_id=_resolver_turno(campos.get("turno", ""), turnos_validos),
        colonia_referencia=colonia.nombre if colonia else None,
    )


def detectar_registros_pendientes(
    errores: list[FilaErrorDemanda],
    turnos_validos: Collection[str],
) -> list[RegistroPendiente]:
    registros = [_construir_registro_pendiente(error, turnos_validos) for error in errores]
    return sorted(registros, key=attrgetter("numero_fila"))
