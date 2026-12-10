"""Caso Traxion del kickoff del hackathon (diapositiva 11), con datos ficticios de DEV.F.

52 colaboradores salen de Chalco a una planta en Cuautitlan Izcalli. Entrada 6:00 am.
Hay vans de 15 y autobuses de 40. Preguntas del jurado: cuantas unidades, cuantas paradas,
cuanto tiempo a bordo y que pregunta el sistema si falta la direccion exacta.

Supuestos del equipo (el kickoff no los define): coordenadas ficticias en 5 zonas de Chalco,
planta y patio ficticios, flota de 4 vans de 15 y 2 autobuses de 40, y 3 registros sin
coordenadas a proposito para el agente copiloto (uno trae colonia de referencia).
"""

import csv
import io
import random

SEMILLA_DEMO = 202612
TOTAL_COLABORADORES = 52
TURNO_ID = "TURNO_MATUTINO"
SEDE_DESTINO = "Planta Cuautitlan Izcalli (ficticia)"
NOMBRE_ARCHIVO_PADRON = "padron_caso_traxion_chalco_52.csv"
PLANTILLA_CASO = "TPL-IND-01"

CENTRO_CHALCO = (19.2647, -98.8975)
ZONAS_CHALCO: tuple[tuple[str, float, float], ...] = (
    ("Chalco Centro", 0.0000, 0.0000),
    ("Chalco Norte", 0.0140, 0.0040),
    ("Chalco Sur", -0.0150, -0.0030),
    ("Chalco Oriente", 0.0030, 0.0160),
    ("Chalco Poniente", -0.0020, -0.0170),
)
DISPERSION_ZONA_GRADOS = 0.0030

UBICACION_PLANTA = {"lat": 19.6450, "lon": -99.2150}
UBICACION_PATIO = {"lat": 19.2800, "lon": -98.9100}

REGISTROS_INCOMPLETOS: tuple[tuple[str, str, str, str], ...] = (
    ("EMP-0050", "", "", "Chalco Centro"),
    ("EMP-0051", "", "", ""),
    ("EMP-0052", "pendiente", "pendiente", ""),
)

ENCABEZADOS_PADRON = (
    "id_empleado",
    "nombre_completo",
    "telefono",
    "curp",
    "lat",
    "lon",
    "colonia_referencia",
    "turno",
    "sede_destino",
)


def _fila_valida(indice: int, generador: random.Random) -> list[str | float]:
    nombre_zona, delta_lat, delta_lon = ZONAS_CHALCO[(indice - 1) % len(ZONAS_CHALCO)]
    dispersion = DISPERSION_ZONA_GRADOS
    lat = round(CENTRO_CHALCO[0] + delta_lat + generador.uniform(-dispersion, dispersion), 6)
    lon = round(CENTRO_CHALCO[1] + delta_lon + generador.uniform(-dispersion, dispersion), 6)
    return [
        f"EMP-{indice:04d}",
        f"Colaborador Demo {indice} {nombre_zona}",
        f"55{generador.randint(10000000, 99999999)}",
        f"DEMO900101HMC{indice:05d}",
        lat,
        lon,
        nombre_zona,
        TURNO_ID,
        SEDE_DESTINO,
    ]


def _fila_incompleta(
    registro: tuple[str, str, str, str],
    generador: random.Random,
) -> list[str]:
    id_empleado, lat, lon, colonia = registro
    numero = int(id_empleado.split("-")[1])
    return [
        id_empleado,
        f"Colaborador Demo {numero} Incompleto",
        f"55{generador.randint(10000000, 99999999)}",
        f"DEMO900101HMC{numero:05d}",
        lat,
        lon,
        colonia,
        TURNO_ID,
        SEDE_DESTINO,
    ]


def generar_padron_csv_texto() -> str:
    generador = random.Random(SEMILLA_DEMO)
    total_validos = TOTAL_COLABORADORES - len(REGISTROS_INCOMPLETOS)
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(ENCABEZADOS_PADRON)
    escritor.writerows(_fila_valida(indice, generador) for indice in range(1, total_validos + 1))
    escritor.writerows(_fila_incompleta(registro, generador) for registro in REGISTROS_INCOMPLETOS)
    return salida.getvalue()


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
