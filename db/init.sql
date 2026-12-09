CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS plantillas_estandar (
    plantilla_id VARCHAR(80) PRIMARY KEY,
    tipo_perfil VARCHAR(50) NOT NULL,
    version VARCHAR(40) NOT NULL,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    datos_json JSONB NOT NULL,
    actualizada_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_plantillas_estandar_tipo_perfil
    ON plantillas_estandar (tipo_perfil);

CREATE TABLE IF NOT EXISTS escenarios (
    escenario_id UUID PRIMARY KEY,
    nombre VARCHAR(200) NOT NULL,
    nombre_cliente VARCHAR(200) NOT NULL,
    region VARCHAR(80) NOT NULL,
    estado VARCHAR(40) NOT NULL,
    plantilla_id VARCHAR(80) NULL REFERENCES plantillas_estandar (plantilla_id) ON DELETE SET NULL,
    version_plantilla VARCHAR(40) NULL,
    total_pasajeros INTEGER NOT NULL DEFAULT 0,
    nombre_destino VARCHAR(200) NOT NULL,
    geometria_destino geometry(POINT, 4326) NOT NULL,
    datos_json JSONB NOT NULL,
    reglas_blandas_json JSONB NULL,
    cumple_nom087 BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por VARCHAR(120) NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_escenarios_region ON escenarios (region);
CREATE INDEX IF NOT EXISTS ix_escenarios_estado ON escenarios (estado);
CREATE INDEX IF NOT EXISTS idx_escenarios_geometria_destino
    ON escenarios USING GIST (geometria_destino);

CREATE TABLE IF NOT EXISTS pasajeros_anonimizados (
    id SERIAL PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    token_pasajero VARCHAR(40) NOT NULL,
    turno_id VARCHAR(60) NOT NULL,
    latitud_nodo DOUBLE PRECISION NOT NULL,
    longitud_nodo DOUBLE PRECISION NOT NULL,
    geometria_nodo geometry(POINT, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_pasajeros_anonimizados_escenario_id
    ON pasajeros_anonimizados (escenario_id);
CREATE INDEX IF NOT EXISTS ix_pasajeros_anonimizados_turno_id
    ON pasajeros_anonimizados (turno_id);
CREATE INDEX IF NOT EXISTS idx_pasajeros_anonimizados_geometria_nodo
    ON pasajeros_anonimizados USING GIST (geometria_nodo);

CREATE TABLE IF NOT EXISTS errores_demanda (
    id SERIAL PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    numero_fila INTEGER NOT NULL,
    motivo VARCHAR(300) NOT NULL,
    contenido_sanitizado TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_errores_demanda_escenario_id
    ON errores_demanda (escenario_id);

CREATE TABLE IF NOT EXISTS excepciones_plantilla (
    excepcion_id VARCHAR(80) PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    datos_json JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_excepciones_plantilla_escenario_id
    ON excepciones_plantilla (escenario_id);

CREATE TABLE IF NOT EXISTS auditorias_as_is (
    escenario_id UUID PRIMARY KEY REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    datos_json JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS reglas_escenario (
    regla_id VARCHAR(80) PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    datos_json JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_reglas_escenario_escenario_id
    ON reglas_escenario (escenario_id);

CREATE TABLE IF NOT EXISTS rutas_optimizadas (
    id SERIAL PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    ruta_id VARCHAR(80) NOT NULL,
    turno_id VARCHAR(60) NOT NULL,
    candidata_ev BOOLEAN NOT NULL DEFAULT FALSE,
    datos_json JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_rutas_optimizadas_escenario_id
    ON rutas_optimizadas (escenario_id);
CREATE INDEX IF NOT EXISTS ix_rutas_optimizadas_ruta_id
    ON rutas_optimizadas (ruta_id);

CREATE TABLE IF NOT EXISTS explicaciones_ruta (
    escenario_id UUID PRIMARY KEY REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    datos_json JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS bitacora_auditoria (
    bitacora_id UUID PRIMARY KEY,
    escenario_id UUID NULL REFERENCES escenarios (escenario_id) ON DELETE SET NULL,
    tipo_evento VARCHAR(60) NOT NULL,
    marca_tiempo TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    datos_json JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_bitacora_auditoria_escenario_id
    ON bitacora_auditoria (escenario_id);
CREATE INDEX IF NOT EXISTS ix_bitacora_auditoria_tipo_evento
    ON bitacora_auditoria (tipo_evento);
CREATE INDEX IF NOT EXISTS ix_bitacora_auditoria_marca_tiempo
    ON bitacora_auditoria (marca_tiempo);

CREATE TABLE IF NOT EXISTS computos_optimizacion (
    id SERIAL PRIMARY KEY,
    escenario_id UUID NOT NULL REFERENCES escenarios (escenario_id) ON DELETE CASCADE,
    cantidad_pasajeros INTEGER NOT NULL,
    tiempo_computo_segundos DOUBLE PRECISION NOT NULL,
    marca_tiempo TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_computos_optimizacion_escenario_id
    ON computos_optimizacion (escenario_id);

INSERT INTO plantillas_estandar (plantilla_id, tipo_perfil, version, activa, datos_json, actualizada_en)
VALUES
    (
        'TPL-IND-01',
        'PLANTA_INDUSTRIAL',
        '2026.1',
        TRUE,
        $${
            "template_id": "TPL-IND-01",
            "name": "Planta Industrial 3 Turnos — Estandar LIPU",
            "profile_type": "PLANTA_INDUSTRIAL",
            "objective_mode": "MINIMIZAR_COSTO_KM",
            "version": "2026.1",
            "active": true,
            "updated_at": "2026-01-01T00:00:00Z",
            "hard_rules": {
                "zero_overcapacity": true,
                "enforce_nom087_sct_2_2017": true,
                "enforce_lft_workday": true,
                "max_continuous_driving_minutes": 300,
                "mandatory_rest_minutes": 30,
                "restricted_zone_ids": [
                    "ZONA-ISO39001-PUE-CRUCE-FERREO",
                    "ZONA-ISO39001-PUE-TRAMO-NORTE"
                ]
            },
            "soft_rules": {
                "max_walking_radius_meters": 600,
                "max_onboard_minutes": 60,
                "target_occupancy_pct": 85.0,
                "min_occupancy_without_justification_pct": 65.0,
                "arrival_buffer_minutes": 15,
                "ev_candidate_max_daily_km": 120.0
            }
        }$$::jsonb,
        '2026-01-01T00:00:00Z'
    ),
    (
        'TPL-CORP-01',
        'CORPORATIVO',
        '2026.1',
        TRUE,
        $${
            "template_id": "TPL-CORP-01",
            "name": "Corporativo Ejecutivo — Estandar LIPU",
            "profile_type": "CORPORATIVO",
            "objective_mode": "MINIMIZAR_COSTO_KM",
            "version": "2026.1",
            "active": true,
            "updated_at": "2026-01-01T00:00:00Z",
            "hard_rules": {
                "zero_overcapacity": true,
                "enforce_nom087_sct_2_2017": true,
                "enforce_lft_workday": true,
                "max_continuous_driving_minutes": 300,
                "mandatory_rest_minutes": 30,
                "restricted_zone_ids": [
                    "ZONA-ISO39001-PUE-CRUCE-FERREO",
                    "ZONA-ISO39001-PUE-TRAMO-NORTE"
                ]
            },
            "soft_rules": {
                "max_walking_radius_meters": 500,
                "max_onboard_minutes": 50,
                "target_occupancy_pct": 85.0,
                "min_occupancy_without_justification_pct": 70.0,
                "arrival_buffer_minutes": 15,
                "ev_candidate_max_daily_km": 120.0
            }
        }$$::jsonb,
        '2026-01-01T00:00:00Z'
    ),
    (
        'TPL-ESC-01',
        'ESCOLAR',
        '2026.1',
        TRUE,
        $${
            "template_id": "TPL-ESC-01",
            "name": "Escolar Seguro — Estandar LIPU Schools",
            "profile_type": "ESCOLAR",
            "objective_mode": "MINIMIZAR_COSTO_KM",
            "version": "2026.1",
            "active": true,
            "updated_at": "2026-01-01T00:00:00Z",
            "hard_rules": {
                "zero_overcapacity": true,
                "enforce_nom087_sct_2_2017": true,
                "enforce_lft_workday": true,
                "max_continuous_driving_minutes": 300,
                "mandatory_rest_minutes": 30,
                "restricted_zone_ids": [
                    "ZONA-ISO39001-PUE-CRUCE-FERREO",
                    "ZONA-ISO39001-PUE-TRAMO-NORTE"
                ]
            },
            "soft_rules": {
                "max_walking_radius_meters": 400,
                "max_onboard_minutes": 45,
                "target_occupancy_pct": 85.0,
                "min_occupancy_without_justification_pct": 65.0,
                "arrival_buffer_minutes": 20,
                "ev_candidate_max_daily_km": 100.0
            }
        }$$::jsonb,
        '2026-01-01T00:00:00Z'
    ),
    (
        'TPL-CAUSA-01',
        'MOVILIDAD_CON_CAUSA',
        '2026.1',
        TRUE,
        $${
            "template_id": "TPL-CAUSA-01",
            "name": "Movilidad con Causa — Fundacion TRAXION",
            "profile_type": "MOVILIDAD_CON_CAUSA",
            "objective_mode": "MAXIMIZAR_BENEFICIARIOS",
            "version": "2026.1",
            "active": true,
            "updated_at": "2026-01-01T00:00:00Z",
            "hard_rules": {
                "zero_overcapacity": true,
                "enforce_nom087_sct_2_2017": true,
                "enforce_lft_workday": true,
                "max_continuous_driving_minutes": 300,
                "mandatory_rest_minutes": 30,
                "restricted_zone_ids": [
                    "ZONA-ISO39001-PUE-CRUCE-FERREO",
                    "ZONA-ISO39001-PUE-TRAMO-NORTE"
                ]
            },
            "soft_rules": {
                "max_walking_radius_meters": 700,
                "max_onboard_minutes": 75,
                "target_occupancy_pct": 85.0,
                "min_occupancy_without_justification_pct": 60.0,
                "arrival_buffer_minutes": 15,
                "ev_candidate_max_daily_km": 120.0
            }
        }$$::jsonb,
        '2026-01-01T00:00:00Z'
    )
ON CONFLICT (plantilla_id) DO NOTHING;
