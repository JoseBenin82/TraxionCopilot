from dataclasses import dataclass

from aplicacion.dominio.geometria import punto_en_poligono


@dataclass(frozen=True)
class ZonaRestringida:
    zona_id: str
    nombre: str
    motivo: str
    turnos_aplicables: tuple[str, ...]
    vertices: tuple[tuple[float, float], ...]


CATALOGO_ZONAS_ISO39001: dict[str, ZonaRestringida] = {
    "ZONA-ISO39001-PUE-CRUCE-FERREO": ZonaRestringida(
        zona_id="ZONA-ISO39001-PUE-CRUCE-FERREO",
        nombre="Cruce Ferreo Industrial Puebla",
        motivo="Riesgo vial critico ISO 39001 por cruce ferroviario sin barrera automatizada.",
        turnos_aplicables=(),
        vertices=(
            (19.0825, -98.2480),
            (19.0825, -98.2390),
            (19.0775, -98.2390),
            (19.0775, -98.2480),
        ),
    ),
    "ZONA-ISO39001-PUE-TRAMO-NORTE": ZonaRestringida(
        zona_id="ZONA-ISO39001-PUE-TRAMO-NORTE",
        nombre="Tramo Norte Periferico Sin Alumbrado",
        motivo="Tramo norte reportado sin alumbrado publico en horario nocturno.",
        turnos_aplicables=("NOCTURNO", "TURNO_3"),
        vertices=(
            (19.1180, -98.2350),
            (19.1180, -98.2100),
            (19.1060, -98.2100),
            (19.1060, -98.2350),
        ),
    ),
}


def buscar_zona_restringida_en_punto(
    latitud: float,
    longitud: float,
    ids_zonas_activas: list[str],
    turno_id: str | None = None,
) -> ZonaRestringida | None:
    turno_normalizado = (turno_id or "").upper()
    for zona_id in ids_zonas_activas:
        zona = CATALOGO_ZONAS_ISO39001.get(zona_id)
        if zona is None:
            continue
        aplica_turno = (
            not zona.turnos_aplicables
            or not turno_normalizado
            or turno_normalizado in zona.turnos_aplicables
        )
        if aplica_turno and punto_en_poligono(latitud, longitud, list(zona.vertices)):
            return zona
    return None


def desplazar_fuera_de_zona(
    latitud: float,
    longitud: float,
    zona: ZonaRestringida,
) -> tuple[float, float]:
    lat_minima = min(vertice[0] for vertice in zona.vertices)
    return (round(lat_minima - 0.0018, 6), round(longitud, 6))
