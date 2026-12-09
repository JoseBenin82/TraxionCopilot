import csv
import json
import random
from pathlib import Path

SEMILLA_DEMO = 202604
CARPETA_SALIDA = Path(__file__).resolve().parent

CLUSTERS_PUEBLA: tuple[tuple[str, float, float], ...] = (
    ("Sanctorum Norte", 19.1045, -98.2580),
    ("Cuautlancingo Centro", 19.0910, -98.2735),
    ("Bosques de San Sebastian", 19.0770, -98.1510),
    ("La Margarita Sur", 19.0120, -98.1815),
    ("Cholula Periferico", 19.0630, -98.3010),
    ("Angelopolis Poniente", 19.0315, -98.2345),
    ("Parque Industrial Finsa", 19.1240, -98.2510),
    ("Amozoc Poniente", 19.0480, -98.1180),
)

TURNOS_PUEBLA: tuple[str, ...] = ("TURNO_1", "TURNO_2", "TURNO_3")


def generar_padron_csv(ruta_csv: Path) -> None:
    generador = random.Random(SEMILLA_DEMO)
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
                "turno",
                "sede_destino",
            ],
        )
        for indice in range(1, 297):
            nombre_zona, lat_base, lon_base = CLUSTERS_PUEBLA[(indice - 1) % len(CLUSTERS_PUEBLA)]
            lat = round(lat_base + generador.uniform(-0.0032, 0.0032), 6)
            lon = round(lon_base + generador.uniform(-0.0032, 0.0032), 6)
            turno = TURNOS_PUEBLA[(indice - 1) % len(TURNOS_PUEBLA)]
            escritor.writerow(
                [
                    f"EMP-{indice:04d}",
                    f"Colaborador Demo {indice} {nombre_zona}",
                    f"222{generador.randint(1000000, 9999999)}",
                    f"DEMO900101HPL{indice:05d}",
                    lat,
                    lon,
                    turno,
                    "Planta Industrial Puebla Norte",
                ],
            )
        filas_invalidas = [
            ["EMP-0297", "Registro Invalido Uno", "2221112233", "XXXX900101HPL00297", "abc", "-98.20", "TURNO_1", "Planta Industrial Puebla Norte"],
            ["EMP-0298", "Registro Invalido Dos", "2221112244", "XXXX900101HPL00298", "95.5", "-98.20", "TURNO_2", "Planta Industrial Puebla Norte"],
            ["EMP-0299", "Registro Fuera Poligono", "2221112255", "XXXX900101HPL00299", "25.6866", "-100.3161", "TURNO_3", "Planta Industrial Puebla Norte"],
            ["EMP-0300", "Registro Vacio", "2221112266", "XXXX900101HPL00300", "", "", "TURNO_1", "Planta Industrial Puebla Norte"],
        ]
        for fila in filas_invalidas:
            escritor.writerow(fila)


def generar_rutas_as_is_json(ruta_json: Path) -> None:
    rutas_manuales = {
        "routes": [
            {
                "route_code": "RUTA-MANUAL-01",
                "shift_id": "TURNO_1",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "05:18",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Sanctorum Dispersion Norte",
                        "location": {"lat": 19.1045, "lon": -98.2580},
                        "assigned_passengers": 12,
                        "max_walking_distance_m": 1150,
                    },
                    {
                        "sequence": 2,
                        "name": "Cuautlancingo Avenida",
                        "location": {"lat": 19.0910, "lon": -98.2735},
                        "assigned_passengers": 11,
                        "max_walking_distance_m": 920,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-02",
                "shift_id": "TURNO_1",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-NORTE",
                "planned_departure_time": "04:55",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Bosques San Sebastian",
                        "location": {"lat": 19.0770, "lon": -98.1510},
                        "assigned_passengers": 13,
                        "max_walking_distance_m": 880,
                    },
                    {
                        "sequence": 2,
                        "name": "La Margarita Sur",
                        "location": {"lat": 19.0120, "lon": -98.1815},
                        "assigned_passengers": 12,
                        "max_walking_distance_m": 1080,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-03",
                "shift_id": "TURNO_1",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "05:05",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Cholula Periferico",
                        "location": {"lat": 19.0630, "lon": -98.3010},
                        "assigned_passengers": 10,
                        "max_walking_distance_m": 1240,
                    },
                    {
                        "sequence": 2,
                        "name": "Angelopolis Poniente",
                        "location": {"lat": 19.0315, "lon": -98.2345},
                        "assigned_passengers": 9,
                        "max_walking_distance_m": 1020,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-04-NOM087",
                "shift_id": "TURNO_2",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "13:10",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Cruce Ferreo Industrial",
                        "location": {"lat": 19.0800, "lon": -98.2435},
                        "assigned_passengers": 14,
                        "max_walking_distance_m": 780,
                    },
                    {
                        "sequence": 2,
                        "name": "Amozoc Poniente",
                        "location": {"lat": 19.0480, "lon": -98.1180},
                        "assigned_passengers": 13,
                        "max_walking_distance_m": 1120,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-05",
                "shift_id": "TURNO_2",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-NORTE",
                "planned_departure_time": "13:05",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Parque Finsa Acceso",
                        "location": {"lat": 19.1240, "lon": -98.2510},
                        "assigned_passengers": 14,
                        "max_walking_distance_m": 690,
                    },
                    {
                        "sequence": 2,
                        "name": "Cuautlancingo Sur",
                        "location": {"lat": 19.0910, "lon": -98.2735},
                        "assigned_passengers": 12,
                        "max_walking_distance_m": 960,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-06",
                "shift_id": "TURNO_3",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "21:15",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Tramo Norte Sin Alumbrado",
                        "location": {"lat": 19.1120, "lon": -98.2220},
                        "assigned_passengers": 15,
                        "max_walking_distance_m": 1050,
                    },
                    {
                        "sequence": 2,
                        "name": "La Margarita Sur",
                        "location": {"lat": 19.0120, "lon": -98.1815},
                        "assigned_passengers": 11,
                        "max_walking_distance_m": 990,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-07",
                "shift_id": "TURNO_3",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "21:05",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Cholula Periferico",
                        "location": {"lat": 19.0630, "lon": -98.3010},
                        "assigned_passengers": 12,
                        "max_walking_distance_m": 850,
                    },
                    {
                        "sequence": 2,
                        "name": "Bosques San Sebastian",
                        "location": {"lat": 19.0770, "lon": -98.1510},
                        "assigned_passengers": 12,
                        "max_walking_distance_m": 910,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-08",
                "shift_id": "TURNO_2",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "13:00",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Sanctorum Norte",
                        "location": {"lat": 19.1045, "lon": -98.2580},
                        "assigned_passengers": 14,
                        "max_walking_distance_m": 810,
                    },
                    {
                        "sequence": 2,
                        "name": "Angelopolis Poniente",
                        "location": {"lat": 19.0315, "lon": -98.2345},
                        "assigned_passengers": 10,
                        "max_walking_distance_m": 890,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-09",
                "shift_id": "TURNO_3",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-NORTE",
                "planned_departure_time": "21:05",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Amozoc Poniente",
                        "location": {"lat": 19.0480, "lon": -98.1180},
                        "assigned_passengers": 13,
                        "max_walking_distance_m": 970,
                    },
                    {
                        "sequence": 2,
                        "name": "Parque Industrial Finsa",
                        "location": {"lat": 19.1240, "lon": -98.2510},
                        "assigned_passengers": 11,
                        "max_walking_distance_m": 840,
                    },
                ],
            },
            {
                "route_code": "RUTA-MANUAL-10",
                "shift_id": "TURNO_1",
                "vehicle_type": "AUTOBUS_45",
                "vehicle_capacity": 45,
                "depot_id": "PATIO-PUE-SUR",
                "planned_departure_time": "05:00",
                "stops": [
                    {
                        "sequence": 1,
                        "name": "Amozoc Poniente",
                        "location": {"lat": 19.0480, "lon": -98.1180},
                        "assigned_passengers": 15,
                        "max_walking_distance_m": 950,
                    },
                    {
                        "sequence": 2,
                        "name": "Parque Industrial Finsa",
                        "location": {"lat": 19.1240, "lon": -98.2510},
                        "assigned_passengers": 13,
                        "max_walking_distance_m": 870,
                    },
                ],
            },
        ],
    }
    ruta_json.write_text(json.dumps(rutas_manuales, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    generar_padron_csv(CARPETA_SALIDA / "padron_puebla_300_pasajeros.csv")
    generar_rutas_as_is_json(CARPETA_SALIDA / "rutas_as_is_puebla.json")
