"""Genera el dataset del Caso Traxion presentado en el kickoff del hackathon (diapositiva 11).

Caso oficial (datos ficticios proporcionados por DEV.F):
    52 colaboradores salen de Chalco a una planta en Cuautitlan Izcalli.
    Entrada: 6:00 am. Hay vans de 15 y autobuses de 40.

Preguntas que la solucion debe responder:
    1. Cuantas unidades?
    2. Cuantas paradas?
    3. Cuanto tiempo a bordo?
    4. Que pregunta si falta la direccion exacta?

Supuestos del equipo (el kickoff no los define):
    - Las coordenadas son ficticias y se reparten en 5 zonas de Chalco alrededor del centro.
    - La ubicacion de la planta y del patio base son ficticias.
    - La flota disponible (4 vans de 15 y 2 autobuses de 40) es un supuesto para la demo.
    - 3 de los 52 registros vienen sin coordenadas a proposito para probar al agente copiloto
      (pregunta 4 del jurado). Uno de ellos trae la colonia como referencia.
"""

import csv
import json
import random
from pathlib import Path

SEMILLA_DEMO = 202612
CARPETA_SALIDA = Path(__file__).resolve().parent
TOTAL_COLABORADORES = 52
TURNO_ID = "TURNO_MATUTINO"
SEDE_DESTINO = "Planta Cuautitlan Izcalli (ficticia)"

# Centro aproximado de Chalco de Diaz Covarrubias; las zonas son desplazamientos ficticios.
CENTRO_CHALCO = (19.2647, -98.8975)
ZONAS_CHALCO: tuple[tuple[str, float, float], ...] = (
    ("Chalco Centro", 0.0000, 0.0000),
    ("Chalco Norte", 0.0140, 0.0040),
    ("Chalco Sur", -0.0150, -0.0030),
    ("Chalco Oriente", 0.0030, 0.0160),
    ("Chalco Poniente", -0.0020, -0.0170),
)

UBICACION_PLANTA = {"lat": 19.6450, "lon": -99.2150}
UBICACION_PATIO = {"lat": 19.2800, "lon": -98.9100}

REGISTROS_INCOMPLETOS = (
    # (id, lat, lon, colonia_referencia, motivo para el agente)
    ("EMP-0050", "", "", "Chalco Centro", "Sin coordenadas; solo se conoce la colonia"),
    ("EMP-0051", "", "", "", "Sin direccion ni colonia"),
    ("EMP-0052", "pendiente", "pendiente", "", "Direccion capturada como texto no valido"),
)


def generar_padron_csv(ruta_csv: Path) -> None:
    generador = random.Random(SEMILLA_DEMO)
    total_validos = TOTAL_COLABORADORES - len(REGISTROS_INCOMPLETOS)
    with ruta_csv.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(
            [
                "id_empleado",
                "nombre_completo",
                "telefono",
                "curp",
                "lat",
                "lon",
                "colonia_referencia",
                "turno",
                "sede_destino",
            ],
        )
        for indice in range(1, total_validos + 1):
            nombre_zona, delta_lat, delta_lon = ZONAS_CHALCO[(indice - 1) % len(ZONAS_CHALCO)]
            lat = round(CENTRO_CHALCO[0] + delta_lat + generador.uniform(-0.0030, 0.0030), 6)
            lon = round(CENTRO_CHALCO[1] + delta_lon + generador.uniform(-0.0030, 0.0030), 6)
            escritor.writerow(
                [
                    f"EMP-{indice:04d}",
                    f"Colaborador Demo {indice} {nombre_zona}",
                    f"55{generador.randint(10000000, 99999999)}",
                    f"DEMO900101HMC{indice:05d}",
                    lat,
                    lon,
                    nombre_zona,
                    TURNO_ID,
                    SEDE_DESTINO,
                ],
            )
        for id_empleado, lat, lon, colonia, _motivo in REGISTROS_INCOMPLETOS:
            numero = int(id_empleado.split("-")[1])
            escritor.writerow(
                [
                    id_empleado,
                    f"Colaborador Demo {numero} Incompleto",
                    f"55{generador.randint(10000000, 99999999)}",
                    f"DEMO900101HMC{numero:05d}",
                    lat,
                    lon,
                    colonia,
                    TURNO_ID,
                    SEDE_DESTINO,
                ],
            )


def construir_escenario() -> dict:
    return {
        "name": "Caso Traxion Kickoff — Chalco a Cuautitlan Izcalli",
        "client_name": SEDE_DESTINO,
        "region": "CDMX y Area Metropolitana",
        "destination_name": SEDE_DESTINO,
        "destination_location": UBICACION_PLANTA,
        "shifts": [
            {"shift_id": TURNO_ID, "name": "Matutino 06:00 h", "arrival_time": "06:00"},
        ],
        "depots": [
            {
                "depot_id": "PATIO-CHALCO",
                "name": "Patio Base Chalco (ficticio)",
                "location": UBICACION_PATIO,
                "available_fleet": [
                    {"vehicle_type": "VAN_15", "capacity": 15, "count": 4, "is_electric": False},
                    {
                        "vehicle_type": "AUTOBUS_40",
                        "capacity": 40,
                        "count": 2,
                        "is_electric": False,
                    },
                ],
            },
        ],
    }


def generar_escenario_json(ruta_json: Path) -> None:
    with ruta_json.open("w", encoding="utf-8") as archivo:
        json.dump(construir_escenario(), archivo, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    generar_padron_csv(CARPETA_SALIDA / "padron_caso_traxion_chalco_52.csv")
    generar_escenario_json(CARPETA_SALIDA / "escenario_caso_traxion_chalco.json")
    print("Dataset del Caso Traxion generado en", CARPETA_SALIDA)
