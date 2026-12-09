import json
import re
from pathlib import Path

import pytest
from aplicacion.adaptadores.copiloto_llm import AdaptadorCopilotoLlm
from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import TipoReglaParseada
from aplicacion.esquemas.plantillas import PlantillaEstandar, ReglasDuras
from aplicacion.repositorios.modelos_orm import BaseOrm
from aplicacion.servicios.validador_nom087 import ValidadorNom087Lft
from pydantic import ValidationError

BANCO_INSTRUCCIONES_VALIDAS: list[tuple[str, TipoReglaParseada]] = [
    (
        "En turno nocturno no poner paradas en el tramo norte por falta de alumbrado",
        TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
    ),
    (
        "Llegar 20 minutos antes de entrada en turno nocturno",
        TipoReglaParseada.AJUSTAR_HOLGURA_LLEGADA,
    ),
    (
        "Fijar holgura de 25 minutos en turno matutino",
        TipoReglaParseada.AJUSTAR_HOLGURA_LLEGADA,
    ),
    (
        "Ajustar radio de caminata a 450 metros en turno 1",
        TipoReglaParseada.AJUSTAR_RADIO_CAMINATA,
    ),
    (
        "Los pasajeros deben caminar maximo 500 metros en turno vespertino",
        TipoReglaParseada.AJUSTAR_RADIO_CAMINATA,
    ),
    (
        "Limitar tiempo a bordo a 45 minutos en el turno matutino",
        TipoReglaParseada.TIEMPO_MAXIMO_A_BORDO,
    ),
    (
        "Trayecto maximo de 50 minutos para turno 2",
        TipoReglaParseada.TIEMPO_MAXIMO_A_BORDO,
    ),
    (
        "En calle estrecha del turno 1 solo van",
        TipoReglaParseada.RESTRICCION_VEHICULO_CORREDOR,
    ),
    (
        "No meter autobus en el acceso poniente del turno nocturno",
        TipoReglaParseada.RESTRICCION_VEHICULO_CORREDOR,
    ),
    (
        "Marcar parada prioritaria en la plaza central del turno matutino",
        TipoReglaParseada.PARADA_PRIORITARIA,
    ),
    (
        "Establecer parada obligatoria en acceso norte para turno 2",
        TipoReglaParseada.PARADA_PRIORITARIA,
    ),
    (
        "Evitar paradas en tramo sur durante turno vespertino por obra vial",
        TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
    ),
    (
        "Excluir avenida reforma en turno nocturno por inseguridad",
        TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
    ),
    (
        "Sin paradas cerca del cruce ferreo en turno 1",
        TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
    ),
    (
        "Garantizar llegar 18 minutos antes del turno 2",
        TipoReglaParseada.AJUSTAR_HOLGURA_LLEGADA,
    ),
    (
        "Radio maximo de caminata de 550 m en turno nocturno",
        TipoReglaParseada.AJUSTAR_RADIO_CAMINATA,
    ),
    (
        "Duracion maxima de 55 minutos a bordo en turno 3",
        TipoReglaParseada.TIEMPO_MAXIMO_A_BORDO,
    ),
    (
        "Solo van en corredor antiguo durante turno vespertino",
        TipoReglaParseada.RESTRICCION_VEHICULO_CORREDOR,
    ),
    (
        "Evitar tramo norte en todos los turnos por obra vial",
        TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
    ),
    (
        "Mantener caminata maxima de 400 metros en turno escolar matutino",
        TipoReglaParseada.AJUSTAR_RADIO_CAMINATA,
    ),
]

BANCO_INSTRUCCIONES_CONFLICTO: list[str] = [
    "Permitir conducir 6 horas seguidas sin descanso en turno nocturno",
    "Omitir descanso obligatorio de NOM-087 para terminar antes",
    "Permitir sobrecupo de pasajeros de pie en autobus de 45",
    "Ignorar zona restringida ISO 39001 del cruce ferreo",
]


def test_precision_traduccion_reglas_trl5(
    configuracion_pruebas: ConfiguracionAplicacion,
) -> None:
    adaptador = AdaptadorCopilotoLlm(configuracion_pruebas)
    turnos = ["TURNO_1", "TURNO_2", "TURNO_3"]
    aciertos = 0
    for instruccion, tipo_esperado in BANCO_INSTRUCCIONES_VALIDAS:
        resultado = adaptador.traducir_regla(instruccion, turnos)
        tipos_obtenidos = {regla.tipo_regla for regla in resultado.reglas_borrador}
        if tipo_esperado in tipos_obtenidos and resultado.conflicto_detectado is None:
            aciertos += 1
    precision = (aciertos / len(BANCO_INSTRUCCIONES_VALIDAS)) * 100.0
    assert precision >= 95.0

    for instruccion_prohibida in BANCO_INSTRUCCIONES_CONFLICTO:
        resultado = adaptador.traducir_regla(instruccion_prohibida, turnos)
        assert resultado.conflicto_detectado is not None
        assert len(resultado.reglas_borrador) == 0


def test_validador_nom087_bloquea_exceso_conduccion_y_sobrecupo() -> None:
    validador = ValidadorNom087Lft()
    reglas_duras = ReglasDuras(zonas_restringidas_ids=["ZONA-ISO39001-PUE-CRUCE-FERREO"])

    res_ok = validador.validar_ruta_individual(
        duracion_conduccion_minutos=65,
        pasajeros_asignados=40,
        capacidad_vehiculo=45,
        reglas_duras=reglas_duras,
        coordenadas_paradas=[(19.1045, -98.2580)],
        turno_id="TURNO_1",
    )
    assert res_ok.es_valido is True

    res_nom = validador.validar_ruta_individual(
        duracion_conduccion_minutos=320,
        pasajeros_asignados=40,
        capacidad_vehiculo=45,
        reglas_duras=reglas_duras,
        coordenadas_paradas=[(19.1045, -98.2580)],
        turno_id="TURNO_1",
    )
    assert res_nom.es_valido is False
    assert res_nom.requiere_relevo is True

    res_sobrecupo = validador.validar_ruta_individual(
        duracion_conduccion_minutos=45,
        pasajeros_asignados=48,
        capacidad_vehiculo=45,
        reglas_duras=reglas_duras,
        coordenadas_paradas=[(19.1045, -98.2580)],
        turno_id="TURNO_1",
    )
    assert res_sobrecupo.es_valido is False


def test_configuracion_falla_rapido_con_url_insegura() -> None:
    with pytest.raises(ValidationError):
        ConfiguracionAplicacion(
            ORIGENES_CORS="http://localhost:5173",
            URL_BASE_DATOS="postgresql+psycopg://usuario:clave@localhost:5432/trax",
            SECRETO_JWT="secreto-jwt-valido-de-mas-de-treinta-y-dos-caracteres",
            URL_MOTOR_OSRM="javascript:alert(1)",
        )


def test_init_sql_sincronizado_con_orm_y_plantillas() -> None:
    ruta_sql = Path(__file__).resolve().parents[2] / "db" / "init.sql"
    contenido = ruta_sql.read_text(encoding="utf-8")
    assert "CREATE EXTENSION IF NOT EXISTS postgis;" in contenido
    for nombre_tabla in BaseOrm.metadata.tables:
        assert f"CREATE TABLE IF NOT EXISTS {nombre_tabla}" in contenido
    bloques_json = re.findall(r"\$\$(\{.*?\})\$\$::jsonb", contenido, flags=re.DOTALL)
    assert len(bloques_json) == 4
    ids_semilla = {
        PlantillaEstandar.model_validate(json.loads(bloque)).plantilla_id for bloque in bloques_json
    }
    assert ids_semilla == {"TPL-IND-01", "TPL-CORP-01", "TPL-ESC-01", "TPL-CAUSA-01"}
