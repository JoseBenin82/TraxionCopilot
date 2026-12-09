from dataclasses import dataclass

from aplicacion.servicios.agente_copiloto.capa_procesamiento import normalizar_texto


@dataclass(frozen=True)
class ColoniaConocida:
    nombre: str
    latitud: float
    longitud: float


# DEBT-AG-04: catalogo ficticio alineado con datos_demo/generar_caso_traxion_chalco.py.
# Para operacion real debe cargarse desde un catalogo geografico oficial (INEGI/SEPOMEX).
COLONIAS_CONOCIDAS: tuple[ColoniaConocida, ...] = (
    ColoniaConocida("Chalco Centro", 19.2647, -98.8975),
    ColoniaConocida("Chalco Norte", 19.2787, -98.8935),
    ColoniaConocida("Chalco Sur", 19.2497, -98.9005),
    ColoniaConocida("Chalco Oriente", 19.2677, -98.8815),
    ColoniaConocida("Chalco Poniente", 19.2627, -98.9145),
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
