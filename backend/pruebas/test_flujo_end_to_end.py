import io
import json
from pathlib import Path

from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol

ESCENARIO_PUEBLA_PAYLOAD = {
    "name": "Corredor Automotriz Puebla — 3 Turnos",
    "client_name": "Planta Industrial Puebla Norte",
    "region": "Puebla",
    "destination_name": "Puerta Principal Planta Puebla",
    "destination_location": {"lat": 19.1265, "lon": -98.2485},
    "shifts": [
        {"shift_id": "TURNO_1", "name": "Matutino 06:00 h", "arrival_time": "06:00"},
        {"shift_id": "TURNO_2", "name": "Vespertino 14:00 h", "arrival_time": "14:00"},
        {"shift_id": "TURNO_3", "name": "Nocturno 22:00 h", "arrival_time": "22:00"},
    ],
    "depots": [
        {
            "depot_id": "PATIO-PUE-NORTE",
            "name": "Patio Base Puebla Norte",
            "location": {"lat": 19.1150, "lon": -98.2620},
            "available_fleet": [
                {"vehicle_type": "AUTOBUS_45", "capacity": 45, "count": 4, "is_electric": False},
                {"vehicle_type": "VAN_20", "capacity": 20, "count": 3, "is_electric": False},
            ],
        },
        {
            "depot_id": "PATIO-PUE-SUR",
            "name": "Patio Base Puebla Sur",
            "location": {"lat": 19.0185, "lon": -98.2020},
            "available_fleet": [
                {"vehicle_type": "AUTOBUS_40", "capacity": 40, "count": 3, "is_electric": True},
                {"vehicle_type": "VAN_15", "capacity": 15, "count": 3, "is_electric": False},
            ],
        },
    ],
}


def construir_csv_demanda_prueba(cantidad_validos: int = 90) -> bytes:
    lineas = ["id_empleado,nombre_completo,telefono,curp,lat,lon,turno,sede_destino"]
    puntos_base = [
        (19.1045, -98.2580),
        (19.0910, -98.2735),
        (19.0770, -98.1510),
        (19.0120, -98.1815),
        (19.0630, -98.3010),
        (19.0315, -98.2345),
    ]
    turnos = ["TURNO_1", "TURNO_2", "TURNO_3"]
    for idx in range(1, cantidad_validos + 1):
        lat_b, lon_b = puntos_base[(idx - 1) % len(puntos_base)]
        lat = round(lat_b + ((idx % 5) - 2) * 0.0005, 6)
        lon = round(lon_b + ((idx % 4) - 1.5) * 0.0005, 6)
        turno = turnos[(idx - 1) % len(turnos)]
        lineas.append(
            f"EMP-{idx:04d},Persona Demo {idx},2221234567,DEMO900101HPL{idx:05d},"
            f"{lat},{lon},{turno},Planta Puebla",
        )
    lineas.append("EMP-BAD1,Invalido,2220001111,DEMO900101HPL99991,no_num,-98.20,TURNO_1,Planta")
    lineas.append("EMP-BAD2,Fuera,2220001112,DEMO900101HPL99992,25.68,-100.31,TURNO_2,Planta")
    return "\n".join(lineas).encode("utf-8")


def test_salud_y_proteccion_jwt(cliente_api: TestClient) -> None:
    salud = cliente_api.get("/api/v1/health")
    assert salud.status_code == 200
    datos_salud = salud.json()
    assert datos_salud["status"] == "healthy"
    assert datos_salud["components"]["solver_ortools"] == "up"

    sin_token = cliente_api.get("/api/v1/scenarios")
    assert sin_token.status_code == 401


def test_flujo_completo_end_to_end_y_cinco_gates(cliente_api: TestClient) -> None:
    enc_planeador = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.puebla")
    enc_supervisor = obtener_encabezados_rol(cliente_api, "SUPERVISOR", "supervisor.puebla")

    resp_esc = cliente_api.post(
        "/api/v1/scenarios",
        json=ESCENARIO_PUEBLA_PAYLOAD,
        headers=enc_planeador,
    )
    assert resp_esc.status_code == 201
    escenario_id = resp_esc.json()["scenario_id"]

    # Gate 1: Ingesta CSV con PII Drop y aislamiento de filas invalidas
    resp_dem = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={
            "file": ("demanda_puebla.csv", io.BytesIO(construir_csv_demanda_prueba(90)), "text/csv")
        },
        data={"snap_to_road_node": "true"},
        headers=enc_planeador,
    )
    assert resp_dem.status_code == 200
    demanda = resp_dem.json()
    assert demanda["valid_passengers_ingested"] == 90
    assert demanda["invalid_rows_isolated"] == 2
    assert set(demanda["pii_columns_dropped"]) == {"nombre_completo", "telefono", "curp"}
    assert demanda["privacy_compliance"]["arco_compliant"] is True

    resp_err_csv = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/demand/errors",
        headers=enc_planeador,
    )
    assert resp_err_csv.status_code == 200
    assert "no_num" in resp_err_csv.text

    # CU-02: Asignacion de plantilla con excepcion ambar y aprobacion de supervisor
    resp_tpl = cliente_api.put(
        f"/api/v1/scenarios/{escenario_id}/template",
        json={
            "template_id": "TPL-IND-01",
            "soft_rule_overrides": {
                "max_walking_radius_meters": 600,
                "max_onboard_minutes": 60,
                "target_occupancy_pct": 55.0,
                "min_occupancy_without_justification_pct": 65.0,
                "arrival_buffer_minutes": 15,
                "ev_candidate_max_daily_km": 120.0,
            },
            "exception_justification": "Arranque de linea turno nocturno",
        },
        headers=enc_planeador,
    )
    assert resp_tpl.status_code == 200
    datos_tpl = resp_tpl.json()
    assert datos_tpl["status"] == "REQUIERE_AUTORIZACION_SUPERVISOR"
    excepcion_id = datos_tpl["exceptions"][0]["exception_id"]

    denegado_planeador = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/template/exceptions/{excepcion_id}/approve",
        json={"approved": True, "justification": "Intento sin rol"},
        headers=enc_planeador,
    )
    assert denegado_planeador.status_code == 403

    aprobado_sup = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/template/exceptions/{excepcion_id}/approve",
        json={"approved": True, "justification": "Acuerdo contractual vigente en Puebla."},
        headers=enc_supervisor,
    )
    assert aprobado_sup.status_code == 200
    assert aprobado_sup.json()["status"] == "APROBADA"

    # CU-03: Auditoria As-Is
    resp_audit = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/audit-as-is",
        json={
            "routes": [
                {
                    "route_code": "RUTA-MANUAL-03-NOM087",
                    "shift_id": "TURNO_1",
                    "vehicle_type": "AUTOBUS_45",
                    "vehicle_capacity": 45,
                    "depot_id": "PATIO-PUE-SUR",
                    "planned_departure_time": "05:30",
                    "stops": [
                        {
                            "sequence": 1,
                            "name": "Parada Lejana",
                            "location": {"lat": 19.0120, "lon": -98.1815},
                            "assigned_passengers": 18,
                            "max_walking_distance_m": 1200,
                        },
                    ],
                },
            ],
        },
        headers=enc_planeador,
    )
    assert resp_audit.status_code == 200
    assert resp_audit.json()["standardization_score"] < 70.0
    assert len(resp_audit.json()["findings"]) >= 2

    # CU-04 Gate 2: PII bloqueada, conflicto NOM-087 bloqueado, regla valida confirmada
    resp_pii = cliente_api.post(
        "/api/v1/parse-rules",
        json={
            "scenario_id": escenario_id,
            "natural_language_instruction": "Avisar a juan@empresa.com sobre turno nocturno",
        },
        headers=enc_planeador,
    )
    assert resp_pii.status_code == 422

    resp_conflicto = cliente_api.post(
        "/api/v1/parse-rules",
        json={
            "scenario_id": escenario_id,
            "natural_language_instruction": "Permitir conducir 6 horas seguidas sin descanso",
        },
        headers=enc_planeador,
    )
    assert resp_conflicto.status_code == 200
    assert resp_conflicto.json()["status"] == "CONFLICTO_REGLA_DURA"

    resp_valida = cliente_api.post(
        "/api/v1/parse-rules",
        json={
            "scenario_id": escenario_id,
            "natural_language_instruction": (
                "En turno nocturno no poner paradas en el tramo norte por falta de alumbrado "
                "y llegar 20 minutos antes de entrada."
            ),
        },
        headers=enc_planeador,
    )
    assert resp_valida.status_code == 200
    datos_regla = resp_valida.json()
    assert datos_regla["status"] == "VALIDA"
    assert len(datos_regla["proposed_rules"]) == 2
    for regla in datos_regla["proposed_rules"]:
        resp_conf = cliente_api.post(
            f"/api/v1/scenarios/{escenario_id}/rules/{regla['rule_id']}/confirm",
            headers=enc_planeador,
        )
        assert resp_conf.status_code == 200
        assert resp_conf.json()["confirmed_by_human"] is True

    # CU-05 Gate 3: Optimizacion determinista OR-Tools + NOM-087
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
    opt = resp_opt.json()
    assert opt["nom087_compliance_pct"] == 100.0
    assert opt["compute_time_seconds"] < 15.0
    assert len(opt["routes"]) >= 3

    # Gate 5 bloquea exportacion ANTES de aprobacion
    bloqueo_export = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/export/geojson",
        headers=enc_supervisor,
    )
    assert bloqueo_export.status_code == 409

    # CU-06: Explicabilidad sin PII + ajuste manual bloqueado en zona ISO 39001 + aprobacion
    resp_expl = cliente_api.post(
        "/api/v1/explain-route",
        json={"scenario_id": escenario_id},
        headers=enc_planeador,
    )
    assert resp_expl.status_code == 200
    assert resp_expl.json()["pii_sent_to_llm"] is False

    primera_ruta = opt["routes"][0]
    primera_parada = primera_ruta["stops"][0]
    bloqueo_zona = cliente_api.patch(
        f"/api/v1/scenarios/{escenario_id}/routes/{primera_ruta['route_id']}/stops",
        json={
            "stops": [
                {
                    "stop_id": parada["stop_id"],
                    "sequence": parada["sequence"],
                    "location": {"lat": 19.0800, "lon": -98.2435}
                    if parada["stop_id"] == primera_parada["stop_id"]
                    else parada["location"],
                }
                for parada in primera_ruta["stops"]
            ],
        },
        headers=enc_planeador,
    )
    assert bloqueo_zona.status_code == 409

    rechazo_sin_motivo = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/routes/{primera_ruta['route_id']}/decision",
        json={"decision": "RECHAZADA"},
        headers=enc_planeador,
    )
    assert rechazo_sin_motivo.status_code == 400

    for ruta in opt["routes"]:
        resp_dec = cliente_api.post(
            f"/api/v1/scenarios/{escenario_id}/routes/{ruta['route_id']}/decision",
            json={"decision": "APROBADA", "notes": "Validada en mapa interactivo"},
            headers=enc_planeador,
        )
        assert resp_dec.status_code == 200

    # Gate 4: Aprobacion formal del escenario
    resp_aprobar = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/approve",
        json={"comments": "Aprobado para arranque operativo"},
        headers=enc_planeador,
    )
    assert resp_aprobar.status_code == 200
    assert resp_aprobar.json()["status"] == "APROBADO"

    # CU-07: Tablero de Impacto y Reporte CSV
    resp_tablero = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/impact-dashboard",
        headers=enc_planeador,
    )
    assert resp_tablero.status_code == 200
    tablero = resp_tablero.json()
    assert tablero["personas"]["nom087_lft_compliance_pct"] == 100.0
    assert tablero["operacion"]["adoption_rate_pct"] == 100.0

    # CU-08 Gate 5: Exportaciones y publicacion TaaS
    resp_manif = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/export/manifest?format=csv",
        headers=enc_supervisor,
    )
    assert resp_manif.status_code == 200
    assert "passenger_tokens" in resp_manif.text

    resp_geo = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/export/geojson",
        headers=enc_supervisor,
    )
    assert resp_geo.status_code == 200
    assert resp_geo.json()["type"] == "FeatureCollection"

    resp_pub = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/publish-taas",
        json={"target_systems": ["ETA_APP", "BUSTRACKER"]},
        headers=enc_supervisor,
    )
    assert resp_pub.status_code == 200
    assert len(resp_pub.json()["dispatches"]) == 2

    # Gobernanza y KPIs TRL 5
    resp_kpis = cliente_api.get("/api/v1/kpis/service", headers=enc_supervisor)
    assert resp_kpis.status_code == 200
    assert resp_kpis.json()["geospatial_math_hallucination_rate_pct"] == 0.0
    assert resp_kpis.json()["arco_audit_traceability_pct"] == 100.0


def test_modo_movilidad_con_causa_cu09(cliente_api: TestClient) -> None:
    enc_fundacion = obtener_encabezados_rol(cliente_api, "FUNDACION_TRAXION", "coord.fundacion")
    resp_esc = cliente_api.post(
        "/api/v1/scenarios",
        json=ESCENARIO_PUEBLA_PAYLOAD,
        headers=enc_fundacion,
    )
    escenario_id = resp_esc.json()["scenario_id"]

    cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={
            "file": ("comunidades.csv", io.BytesIO(construir_csv_demanda_prueba(60)), "text/csv")
        },
        headers=enc_fundacion,
    )
    cliente_api.put(
        f"/api/v1/scenarios/{escenario_id}/template",
        json={"template_id": "TPL-CAUSA-01"},
        headers=enc_fundacion,
    )
    resp_opt = cliente_api.post(
        "/api/v1/optimize-routes",
        json={
            "scenario_id": escenario_id,
            "social_cause_budget": {"max_donated_units": 2, "max_donated_km": 90.0},
        },
        headers=enc_fundacion,
    )
    assert resp_opt.status_code == 200
    assert resp_opt.json()["objective_mode"] == "MAXIMIZAR_BENEFICIARIOS"

    resp_tablero = cliente_api.get(
        f"/api/v1/scenarios/{escenario_id}/impact-dashboard",
        headers=enc_fundacion,
    )
    assert resp_tablero.status_code == 200
    assert resp_tablero.json()["impacto_social"]["beneficiaries_served"] > 0


def test_sla_300_pasajeros_padron_puebla(cliente_api: TestClient) -> None:
    raiz_proyecto = Path(__file__).resolve().parents[2]
    ruta_csv = raiz_proyecto / "datos_demo" / "padron_puebla_300_pasajeros.csv"
    ruta_as_is = raiz_proyecto / "datos_demo" / "rutas_as_is_puebla.json"
    assert ruta_csv.exists()
    assert ruta_as_is.exists()

    enc_planeador = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.sla")
    resp_esc = cliente_api.post(
        "/api/v1/scenarios",
        json=ESCENARIO_PUEBLA_PAYLOAD,
        headers=enc_planeador,
    )
    assert resp_esc.status_code == 201
    escenario_id = resp_esc.json()["scenario_id"]

    resp_dem = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/demand",
        files={"file": (ruta_csv.name, ruta_csv.read_bytes(), "text/csv")},
        data={"snap_to_road_node": "true"},
        headers=enc_planeador,
    )
    assert resp_dem.status_code == 200
    assert resp_dem.json()["valid_passengers_ingested"] == 296
    assert resp_dem.json()["invalid_rows_isolated"] == 4

    cliente_api.put(
        f"/api/v1/scenarios/{escenario_id}/template",
        json={"template_id": "TPL-IND-01"},
        headers=enc_planeador,
    )
    resp_audit = cliente_api.post(
        f"/api/v1/scenarios/{escenario_id}/audit-as-is",
        json=json.loads(ruta_as_is.read_text(encoding="utf-8")),
        headers=enc_planeador,
    )
    assert resp_audit.status_code == 200

    resp_opt = cliente_api.post(
        "/api/v1/optimize-routes",
        json={"scenario_id": escenario_id, "cartography_provider": "OSRM"},
        headers=enc_planeador,
    )
    assert resp_opt.status_code == 200
    datos_opt = resp_opt.json()
    assert datos_opt["compute_time_seconds"] < 15.0
    assert datos_opt["nom087_compliance_pct"] == 100.0
    assert datos_opt["avg_standardization_score"] >= 85.0

