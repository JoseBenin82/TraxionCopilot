import math

RADIO_TIERRA_METROS = 6371000.0
PASO_MALLA_VIAL_GRADOS = 0.00045


def calcular_distancia_haversine_metros(
    lat_origen: float,
    lon_origen: float,
    lat_destino: float,
    lon_destino: float,
) -> float:
    lat_1 = math.radians(lat_origen)
    lat_2 = math.radians(lat_destino)
    delta_lat = math.radians(lat_destino - lat_origen)
    delta_lon = math.radians(lon_destino - lon_origen)
    factor_a = (
        math.sin(delta_lat / 2.0) ** 2
        + math.cos(lat_1) * math.cos(lat_2) * math.sin(delta_lon / 2.0) ** 2
    )
    angulo = 2.0 * math.atan2(math.sqrt(factor_a), math.sqrt(max(0.0, 1.0 - factor_a)))
    return RADIO_TIERRA_METROS * angulo


def calcular_distancia_vial_estimada_metros(
    lat_origen: float,
    lon_origen: float,
    lat_destino: float,
    lon_destino: float,
    factor_tortuosidad: float = 1.28,
) -> float:
    distancia_recta = calcular_distancia_haversine_metros(
        lat_origen,
        lon_origen,
        lat_destino,
        lon_destino,
    )
    return distancia_recta * factor_tortuosidad


def proyectar_a_nodo_vial(latitud: float, longitud: float) -> tuple[float, float]:
    lat_proyectada = round(round(latitud / PASO_MALLA_VIAL_GRADOS) * PASO_MALLA_VIAL_GRADOS, 6)
    lon_proyectada = round(round(longitud / PASO_MALLA_VIAL_GRADOS) * PASO_MALLA_VIAL_GRADOS, 6)
    return (lat_proyectada, lon_proyectada)


def punto_en_poligono(latitud: float, longitud: float, vertices: list[tuple[float, float]]) -> bool:
    if len(vertices) < 3:
        return False
    dentro = False
    indice_previo = len(vertices) - 1
    for indice_actual, (lat_i, lon_i) in enumerate(vertices):
        lat_j, lon_j = vertices[indice_previo]
        cruza_lat = (lat_i > latitud) != (lat_j > latitud)
        if cruza_lat:
            denominador = (lat_j - lat_i) or 1e-12
            lon_interseccion = lon_i + (latitud - lat_i) * (lon_j - lon_i) / denominador
            if longitud < lon_interseccion:
                dentro = not dentro
        indice_previo = indice_actual
    return dentro


def _codificar_valor_polilinea(valor: int) -> str:
    desplazado = ~(valor << 1) if valor < 0 else (valor << 1)
    caracteres: list[str] = []
    while desplazado >= 0x20:
        caracteres.append(chr((0x20 | (desplazado & 0x1F)) + 63))
        desplazado >>= 5
    caracteres.append(chr(desplazado + 63))
    return "".join(caracteres)


def codificar_polilinea(puntos: list[tuple[float, float]]) -> str:
    resultado: list[str] = []
    lat_anterior = 0
    lon_anterior = 0
    for latitud, longitud in puntos:
        lat_entera = round(latitud * 1e5)
        lon_entera = round(longitud * 1e5)
        resultado.append(_codificar_valor_polilinea(lat_entera - lat_anterior))
        resultado.append(_codificar_valor_polilinea(lon_entera - lon_anterior))
        lat_anterior = lat_entera
        lon_anterior = lon_entera
    return "".join(resultado)


def _decodificar_componente_polilinea(cadena: str, indice: int) -> tuple[int, int]:
    resultado = 0
    desplazamiento = 0
    while indice < len(cadena):
        bloque = ord(cadena[indice]) - 63
        indice += 1
        resultado |= (bloque & 0x1F) << desplazamiento
        desplazamiento += 5
        if bloque < 0x20:
            break
    delta = ~(resultado >> 1) if (resultado & 1) else (resultado >> 1)
    return (delta, indice)


def decodificar_polilinea(cadena: str) -> list[tuple[float, float]]:
    puntos: list[tuple[float, float]] = []
    indice = 0
    latitud = 0
    longitud = 0
    while indice < len(cadena):
        delta_lat, indice = _decodificar_componente_polilinea(cadena, indice)
        delta_lon, indice = _decodificar_componente_polilinea(cadena, indice)
        latitud += delta_lat
        longitud += delta_lon
        puntos.append((round(latitud / 1e5, 6), round(longitud / 1e5, 6)))
    return puntos


def construir_circulo_geocerca(
    latitud: float,
    longitud: float,
    radio_metros: float,
    cantidad_lados: int = 16,
) -> list[list[float]]:
    grados_lat = radio_metros / 111320.0
    coseno_lat = max(0.01, math.cos(math.radians(latitud)))
    grados_lon = radio_metros / (111320.0 * coseno_lat)
    anillo: list[list[float]] = []
    for paso in range(cantidad_lados + 1):
        angulo = 2.0 * math.pi * (paso % cantidad_lados) / cantidad_lados
        lon_punto = round(longitud + grados_lon * math.cos(angulo), 6)
        lat_punto = round(latitud + grados_lat * math.sin(angulo), 6)
        anillo.append([lon_punto, lat_punto])
    return anillo


def hora_a_minutos(hora_texto: str) -> int:
    partes = hora_texto.strip().split(":")
    if len(partes) != 2:
        raise ValueError(f"Formato de hora invalido: {hora_texto}")
    horas = int(partes[0])
    minutos = int(partes[1])
    return horas * 60 + minutos


def minutos_a_hora(total_minutos: int) -> str:
    normalizado = total_minutos % (24 * 60)
    horas = normalizado // 60
    minutos = normalizado % 60
    return f"{horas:02d}:{minutos:02d}"
