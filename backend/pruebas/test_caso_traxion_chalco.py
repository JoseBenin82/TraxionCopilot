"""Caso Traxion del kickoff (diapositiva 11): 52 colaboradores de Chalco a Cuautitlan Izcalli.

Verifica que el flujo existente procesa el caso y deja aislados los 3 registros
incompletos que el agente copiloto debera resolver con el planeador.
"""

import importlib.util
import io
from pathlib import Path
from types import ModuleType

from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol

CARPETA_DATOS = Path(__file__).resolve().parents[2] / "datos_demo"


def _cargar_generador() -> ModuleType:
    ruta = CARPETA_DATOS / "generar_caso_traxion_chalco.py"
    especificacion = importlib.util.spec_from_file_location("generador_chalco", ruta)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def test_caso_traxion_chalco_ingesta_y_optimizacion(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    generador = _cargar_generador()
    ruta_csv = tmp_path / "padron_chalco.csv"
    generador.generar_padron_csv(ruta_csv)
    enc_planeador = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")

    resp_esc = cliente_api.post(
        "/api/v1/scenarios",
        json=generador.construir_escenario(),
        headers=enc_planeador,
    )
    assert resp_esc.status_code == 201
    escenario_id = resp_esc.json()["scenario_id"]

    resp_dem = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={"file": ("padron_chalco.csv", io.BytesIO(ruta_csv.read_bytes()), "text/csv")},
        data={"snap_to_road_node": "true"},
        headers=enc_planeador,
    )
    assert resp_dem.status_code == 200
    demanda = resp_dem.json()
    assert demanda["total_rows_received"] == 52
    assert demanda["valid_passengers_ingested"] == 49
    assert demanda["invalid_rows_isolated"] == 3

    resp_err = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/demand/errors",
        headers=enc_planeador,
    )
    assert resp_err.status_code == 200
    assert "turno=TURNO_MATUTINO,colonia=Chalco Centro" in resp_err.text
    assert "Colaborador Demo" not in resp_err.text
    assert "DEMO900101" not in resp_err.text

    resp_tpl = cliente_api.put(
        f"/api/v1/scenarios/{escenario_id}/template",
        json={"template_id": "TPL-IND-01"},
        headers=enc_planeador,
    )
    assert resp_tpl.status_code == 200

    resp_opt = cliente_api.post(
        "/api/v1/optimize-routes",
        json={
            "scenario_id": escenario_id,
            "cartography_provider": "OSRM",
            "use_historical_traffic": True,
        },
        headers=enc_planeador,
    )
    assert resp_opt.status_code == 200
    rutas = resp_opt.json()["routes"]
    assert len(rutas) >= 1
    assert sum(len(ruta["stops"]) for ruta in rutas) >= 1
