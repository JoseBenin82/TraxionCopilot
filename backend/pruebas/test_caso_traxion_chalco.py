"""Caso Traxion del kickoff (diapositiva 11): 52 colaboradores de Chalco a Cuautitlan Izcalli.

Verifica que el flujo existente procesa el caso y deja aislados los 3 registros
incompletos que el agente copiloto debera resolver con el planeador.
"""

from pathlib import Path

from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_caso_chalco import (
    asignar_plantilla_industrial,
    cargar_padron_chalco,
    crear_escenario_chalco,
)


def test_caso_traxion_chalco_ingesta_y_optimizacion(
    cliente_api: TestClient, tmp_path: Path
) -> None:
    enc_planeador = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, enc_planeador)

    demanda = cargar_padron_chalco(cliente_api, enc_planeador, escenario_id, tmp_path)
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

    asignar_plantilla_industrial(cliente_api, enc_planeador, escenario_id)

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
