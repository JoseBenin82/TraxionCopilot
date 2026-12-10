"""Pruebas: el agente responde costos y KPIs leyendo el tablero de impacto del motor.

El agente no calcula cifras: las toma del ServicioImpactoExportacion. Las pruebas comparan
el texto del chat contra GET /impact-dashboard para asegurar que son las mismas cifras.
"""

import pytest
from aplicacion.esquemas.agente_copiloto import IntencionPlaneador
from aplicacion.esquemas.impacto_exportacion import TableroImpacto
from aplicacion.servicios.agente_copiloto.capa_respuesta import obtener_interprete_entrenado
from aplicacion.servicios.agente_copiloto.redaccion_impacto import (
    MENSAJE_SIN_RUTAS_IMPACTO,
    redactar_impacto,
)
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_agente import conversar, instalar_agente
from pruebas.utilidades_caso_chalco import crear_escenario_chalco
from pruebas.utilidades_geocodificacion import transporte_sin_red


def _ejecutar_demo(cliente_api: TestClient) -> tuple[str, dict[str, str]]:
    instalar_agente(cliente_api, transporte_sin_red())
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    respuesta = cliente_api.post("/api/v1/demo/caso-traxion", headers=encabezados)
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["scenario_id"], encabezados


def _tablero(cliente_api: TestClient, encabezados: dict[str, str], escenario_id: str) -> dict:
    respuesta = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/impact-dashboard",
        headers=encabezados,
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


@pytest.mark.parametrize(
    "mensaje",
    [
        "¿cuánto cuesta la ruta?",
        "¿cuánto ahorramos?",
        "dame los KPIs",
        "¿cuánto CO2 evitamos?",
        "cuanto diesel se ahorra",
        "¿y las emisiones?",
        "¿hay rutas eléctricas?",
    ],
)
def test_preguntas_de_costo_y_kpis_se_detectan_por_regla(mensaje: str) -> None:
    interpretacion = obtener_interprete_entrenado().interpretar(mensaje)

    assert interpretacion.intencion == IntencionPlaneador.PREGUNTAR_IMPACTO
    assert interpretacion.confianza == 1.0


@pytest.mark.parametrize(
    "mensaje",
    ["hay que ahorrar costos", "prioriza menos costo", "menos costo", "queremos ahorrar"],
)
def test_elegir_prioridad_de_costo_no_se_confunde_con_kpis(mensaje: str) -> None:
    interpretacion = obtener_interprete_entrenado().interpretar(mensaje)

    assert interpretacion.intencion == IntencionPlaneador.RESPONDER_DATO_SERVICIO


def test_chat_responde_costos_y_kpis_con_las_cifras_del_tablero(cliente_api: TestClient) -> None:
    escenario_id, encabezados = _ejecutar_demo(cliente_api)
    tablero = _tablero(cliente_api, encabezados, escenario_id)

    respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": "¿cuánto ahorramos?"})

    mensaje = respuesta["assistant_message"]
    assert respuesta["intent"] == "PREGUNTAR_IMPACTO"
    assert "Indicadores del tablero de impacto" in mensaje
    assert "benchmark corporativo del Informe Integrado Traxión 2025" in mensaje
    ahorro = tablero["finanzas"]["total_cost_savings_monthly_mxn"]
    assert f"${ahorro:,.0f} MXN" in mensaje
    co2 = tablero["planeta_asg"]["avoided_emissions_monthly_kgco2e"]
    assert f"{co2:,.1f} kg CO2e" in mensaje
    assert f"máximo de {tablero['personas']['max_onboard_minutes']} min" in mensaje
    assert respuesta["llm_used"] is False
    assert respuesta["pii_sent_to_llm"] is False


def test_sin_rutas_optimizadas_no_inventa_cifras(cliente_api: TestClient) -> None:
    instalar_agente(cliente_api, transporte_sin_red())
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)

    respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": "dame los KPIs"})

    assert MENSAJE_SIN_RUTAS_IMPACTO in respuesta["assistant_message"]
    assert "MXN" not in respuesta["assistant_message"]


def test_rutas_desactualizadas_no_reportan_kpis_viejos(cliente_api: TestClient) -> None:
    escenario_id, encabezados = _ejecutar_demo(cliente_api)
    conversar(cliente_api, encabezados, escenario_id, {"message": "usa la colonia"})

    respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": "¿cuánto cuesta?"})

    assert MENSAJE_SIN_RUTAS_IMPACTO in respuesta["assistant_message"]


def test_redaccion_incluye_impacto_social_cuando_existe(cliente_api: TestClient) -> None:
    escenario_id, encabezados = _ejecutar_demo(cliente_api)
    datos = _tablero(cliente_api, encabezados, escenario_id)
    datos["impacto_social"] = {
        "beneficiaries_served": 30,
        "donated_km_used": 120.0,
        "beneficiaries_per_donated_km": 0.25,
    }

    texto = redactar_impacto(TableroImpacto.model_validate(datos))

    assert "Impacto social: 30 beneficiarios con 120.0 km donados." in texto
