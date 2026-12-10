"""Pruebas AG-05: POST /api/v1/demo/caso-traxion responde las 4 preguntas del jurado.

Las cifras salen del motor de optimizacion; las pruebas verifican que sean consistentes
entre si, no un valor fijo, para no acoplarse a la implementacion del motor.
"""

import csv
import importlib.util
import io
from pathlib import Path

from aplicacion.servicios.agente_copiloto.caso_traxion_chalco import generar_padron_csv_texto
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_agente import conversar, instalar_agente
from pruebas.utilidades_geocodificacion import transporte_sin_red

RUTA_SCRIPT_DATOS = (
    Path(__file__).resolve().parents[2] / "datos_demo" / "generar_caso_traxion_chalco.py"
)


def _ejecutar_demo(cliente_api: TestClient) -> tuple[dict, dict[str, str]]:
    instalar_agente(cliente_api, transporte_sin_red())
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    respuesta = cliente_api.post("/api/v1/demo/caso-traxion", headers=encabezados)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json(), encabezados


def test_ag05_responde_las_cuatro_preguntas_del_jurado(cliente_api: TestClient) -> None:
    caso, _encabezados = _ejecutar_demo(cliente_api)

    assert caso["total_collaborators"] == 52
    assert caso["optimized_passengers"] == 49
    rutas = caso["routes"]
    assert caso["units_total"] == len(rutas) >= 1
    assert sum(caso["units_by_type"].values()) == caso["units_total"]
    assert caso["stops_total"] == sum(ruta["stops"] for ruta in rutas) >= 1
    assert caso["max_onboard_minutes"] == max(ruta["max_onboard_minutes"] for ruta in rutas)
    assert caso["onboard_limit_minutes"] == 60
    assert sum(ruta["assigned_passengers"] for ruta in rutas) == 49


def test_ag05_preguntas_del_agente_por_falta_de_direccion(cliente_api: TestClient) -> None:
    caso, _encabezados = _ejecutar_demo(cliente_api)

    preguntas = caso["agent_questions"]
    servicio = [p["service_data"] for p in preguntas if p["row"] is None]
    registros = {p["row"]: p for p in preguntas if p["row"] is not None}
    assert servicio == ["PLANTILLA", "PRIORIDAD"]
    assert sorted(registros) == [51, 52, 53]
    assert registros[51]["options"] == ["PROVIDE_ADDRESS", "USE_NEIGHBORHOOD", "EXCLUDE"]
    assert "Chalco Centro" in registros[51]["question"]
    assert registros[52]["options"] == ["PROVIDE_ADDRESS", "EXCLUDE"]
    assert "3 de ellas por registros sin dirección exacta" in caso["summary"]


def test_ag05_semaforo_coincide_con_las_alertas(cliente_api: TestClient) -> None:
    caso, _encabezados = _ejecutar_demo(cliente_api)

    semaforos = {alerta["traffic_light"] for alerta in caso["rule_alerts"]}
    esperado = "ROJO" if "ROJO" in semaforos else "AMARILLO" if semaforos else "VERDE"
    assert caso["traffic_light"] == esperado
    for alerta in caso["rule_alerts"]:
        es_blanda = alerta["rule_type"] == "BLANDA"
        assert alerta["requires_supervisor_exception"] is es_blanda


def test_ag05_no_expone_datos_personales(cliente_api: TestClient) -> None:
    caso, _encabezados = _ejecutar_demo(cliente_api)

    texto = str(caso)
    assert "Colaborador Demo" not in texto
    assert "DEMO900101" not in texto
    assert "EMP-00" not in texto


def test_ag05_el_chat_continua_sobre_el_escenario_del_demo(cliente_api: TestClient) -> None:
    caso, encabezados = _ejecutar_demo(cliente_api)
    escenario_id = caso["scenario_id"]

    estado = conversar(cliente_api, encabezados, escenario_id, {"message": "¿qué falta?"})
    assert estado["agent_state"] == "FALTA_UBICACION"
    assert [p["row"] for p in estado["pending_items"]] == [51, 52, 53]

    for mensaje in ("usa la colonia", "excluyelo", "excluyelo"):
        respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": mensaje})
    assert respuesta["agent_state"] == "LISTO_PARA_OPTIMIZAR"
    assert "vuelve a optimizar" in respuesta["assistant_message"]


def test_ag05_rol_sin_permiso_no_ejecuta_demo(cliente_api: TestClient) -> None:
    encabezados_cso = obtener_encabezados_rol(cliente_api, "COMERCIAL_CSO", "cso.demo")

    respuesta = cliente_api.post("/api/v1/demo/caso-traxion", headers=encabezados_cso)

    assert respuesta.status_code == 403


def test_ag05_script_de_datos_demo_exporta_el_mismo_caso(tmp_path: Path) -> None:
    especificacion = importlib.util.spec_from_file_location("datos_chalco", RUTA_SCRIPT_DATOS)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)

    modulo.exportar_dataset(tmp_path)

    exportado = (tmp_path / "padron_caso_traxion_chalco_52.csv").read_text(encoding="utf-8")
    filas = list(csv.reader(io.StringIO(exportado)))
    assert exportado == generar_padron_csv_texto()
    assert len(filas) == 53
    assert (tmp_path / "escenario_caso_traxion_chalco.json").exists()
