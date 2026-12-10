from dataclasses import dataclass

from aplicacion.servicios.agente_copiloto.capa_procesamiento import normalizar_texto
from aplicacion.servicios.agente_copiloto.caso_traxion_chalco import (
    CENTRO_CHALCO,
    ZONAS_CHALCO,
)


@dataclass(frozen=True)
class ColoniaConocida:
    nombre: str
    latitud: float
    longitud: float


# DEBT-AG-04: catalogo ficticio derivado de las zonas del Caso Traxion Chalco.
# Para operacion real debe cargarse desde un catalogo geografico oficial (INEGI/SEPOMEX).
COLONIAS_CONOCIDAS: tuple[ColoniaConocida, ...] = tuple(
    ColoniaConocida(nombre, CENTRO_CHALCO[0] + delta_lat, CENTRO_CHALCO[1] + delta_lon)
    for nombre, delta_lat, delta_lon in ZONAS_CHALCO
)

_COLONIAS_POR_NOMBRE_NORMALIZADO: dict[str, ColoniaConocida] = {
    normalizar_texto(colonia.nombre): colonia for colonia in COLONIAS_CONOCIDAS
}


def buscar_colonia(nombre: str | None) -> ColoniaConocida | None:
    if not nombre:
        return None
    return _COLONIAS_POR_NOMBRE_NORMALIZADO.get(normalizar_texto(nombre))


def encontrar_colonia_en_texto(texto_normalizado: str) -> ColoniaConocida | None:
    return next(
        (
            colonia
            for nombre_norm, colonia in _COLONIAS_POR_NOMBRE_NORMALIZADO.items()
            if nombre_norm in texto_normalizado
        ),
        None,
    )
