"""Pruebas AG-04: avisar en el chat las reglas de la plantilla que no se pueden cumplir.

El calculo de rutas es del motor de optimizacion; aqui solo se lee su resultado y se explica.
"""

from uuid import UUID, uuid4

import pytest
from aplicacion.dominio.enumeraciones import EstadoAprobacionRuta, TipoVehiculo
from aplicacion.errores import ErrorInfactibilidad
from aplicacion.esquemas.agente_copiloto import (
    EstadoAgente,
    ReglaPlantilla,
    Semaforo,
    TipoRegla,
)
from aplicacion.esquemas.optimizacion import ParadaRuta, PlanRuta, ValidacionNom087
from aplicacion.esquemas.plantillas import ReglasBlandas
from aplicacion.esquemas.sistema import PuntoGeografico
from aplicacion.servicios.agente_copiloto.estado_agente import (
    evaluar_resultado_optimizacion,
    puede_optimizar,
)
from aplicacion.servicios.agente_copiloto.evaluacion_reglas import (
    alerta_por_infactibilidad,
    calcular_semaforo,
    evaluar_alertas_ruta,
    evaluar_cumplimiento_rutas,
)
from aplicacion.servicios.agente_copiloto.revision_optimizacion import (
    ServicioRevisionOptimizacion,
)
from aplicacion.servicios.agente_copiloto.sesion_agente import AlmacenSesionesAgente
from fastapi.testclient import TestClient
from pruebas.conftest import obtener_encabezados_rol
from pruebas.utilidades_agente import USUARIO_PLANEADOR, conversar, instalar_agente
from pruebas.utilidades_caso_chalco import cargar_padron_chalco, crear_escenario_chalco
from pruebas.utilidades_geocodificacion import transporte_sin_red

REGLAS_INDUSTRIALES = ReglasBlandas()


def _parada(caminata_maxima_m: float) -> ParadaRuta:
    return ParadaRuta(
        parada_id="P-01",
        secuencia=1,
        nombre="Parada demo",
        ubicacion=PuntoGeografico(latitud=19.26, longitud=-98.89),
        hora_llegada_programada="05:10",
        cantidad_pasajeros_abordando=10,
        caminata_maxima_pasajero_m=caminata_maxima_m,
    )


def _ruta(**cambios: object) -> PlanRuta:
    valores: dict[str, object] = {
        "ruta_id": "RUTA-PRUEBA-01",
        "escenario_id": uuid4(),
        "turno_id": "TURNO_MATUTINO",
        "patio_id": "PATIO-CHALCO",
        "tipo_vehiculo": TipoVehiculo.AUTOBUS_40,
        "capacidad_vehiculo": 40,
        "pasajeros_asignados": 36,
        "ocupacion_pct": 90.0,
        "km_totales": 40.0,
        "km_vacio": 5.0,
        "duracion_estimada_minutos": 55,
        "tiempo_maximo_pasajero_a_bordo_minutos": 50,
        "hora_eta_destino": "05:40",
        "holgura_llegada_lograda_minutos": 20,
        "puntaje_estandarizacion": 95.0,
        "validacion_nom087": ValidacionNom087(
            cumple=True,
            minutos_conduccion_continua=55,
            descanso_requerido_programado=False,
        ),
        "candidata_ev": False,
        "intensidad_carbono_gco2e_pax_km": 12.0,
        "litros_diesel_estimados": 9.0,
        "estado_aprobacion": EstadoAprobacionRuta.PENDIENTE,
        "polilinea_geometria": "",
        "paradas": [_parada(300.0)],
    }
    valores.update(cambios)
    return PlanRuta(**valores)


def _error_infactible() -> ErrorInfactibilidad:
    return ErrorInfactibilidad(
        codigo="SOLVER_INFEASIBLE",
        mensaje="No hay flota suficiente para el turno.",
        restriccion_causante="Capacidad total de 15 lugares para 49 pasajeros.",
        acciones_sugeridas=["Agregar unidades"],
    )


class OptimizadorInfactible:
    def optimizar_escenario(self, _solicitud: object, _usuario: object) -> None:
        raise _error_infactible()


def test_ag04_ruta_que_cumple_todo_queda_en_verde() -> None:
    alertas = evaluar_alertas_ruta(_ruta(), REGLAS_INDUSTRIALES)

    assert alertas == []
    assert calcular_semaforo(alertas) == Semaforo.VERDE


def test_ag04_tiempo_a_bordo_excedido_es_regla_blanda_amarilla() -> None:
    alertas = evaluar_alertas_ruta(
        _ruta(tiempo_maximo_pasajero_a_bordo_minutos=220), REGLAS_INDUSTRIALES
    )

    assert len(alertas) == 1
    alerta = alertas[0]
    assert alerta.regla == ReglaPlantilla.TIEMPO_MAXIMO_A_BORDO
    assert alerta.tipo_regla == TipoRegla.BLANDA
    assert alerta.semaforo == Semaforo.AMARILLO
    assert alerta.requiere_excepcion_supervisor
    assert (alerta.valor_obtenido, alerta.limite) == (220, 60)
    assert "SUPERVISOR" in alerta.mensaje


@pytest.mark.parametrize(
    ("cambios", "regla_esperada"),
    [
        ({"ocupacion_pct": 40.0}, ReglaPlantilla.OCUPACION_MINIMA),
        ({"paradas": [_parada(900.0)]}, ReglaPlantilla.CAMINATA_MAXIMA),
        ({"holgura_llegada_lograda_minutos": 3}, ReglaPlantilla.HOLGURA_LLEGADA),
    ],
)
def test_ag04_otras_reglas_blandas_de_la_plantilla(
    cambios: dict, regla_esperada: ReglaPlantilla
) -> None:
    alertas = evaluar_alertas_ruta(_ruta(**cambios), REGLAS_INDUSTRIALES)

    assert [alerta.regla for alerta in alertas] == [regla_esperada]
    assert alertas[0].semaforo == Semaforo.AMARILLO


@pytest.mark.parametrize(
    ("cambios", "regla_esperada"),
    [
        ({"pasajeros_asignados": 45}, ReglaPlantilla.CERO_SOBRECUPO),
        (
            {
                "validacion_nom087": ValidacionNom087(
                    cumple=False,
                    minutos_conduccion_continua=320,
                    descanso_requerido_programado=False,
                ),
            },
            ReglaPlantilla.CONDUCCION_CONTINUA_NOM087,
        ),
    ],
)
def test_ag04_reglas_duras_son_rojas_y_bloquean(
    cambios: dict, regla_esperada: ReglaPlantilla
) -> None:
    alertas = evaluar_alertas_ruta(_ruta(**cambios), REGLAS_INDUSTRIALES)

    assert [alerta.regla for alerta in alertas] == [regla_esperada]
    assert alertas[0].tipo_regla == TipoRegla.DURA
    assert alertas[0].semaforo == Semaforo.ROJO
    assert not alertas[0].requiere_excepcion_supervisor


def test_ag04_semaforo_general_toma_la_alerta_mas_grave() -> None:
    rutas = [
        _ruta(tiempo_maximo_pasajero_a_bordo_minutos=200),
        _ruta(ruta_id="RUTA-PRUEBA-02", pasajeros_asignados=41),
    ]

    alertas = evaluar_cumplimiento_rutas(rutas, REGLAS_INDUSTRIALES)

    assert {alerta.semaforo for alerta in alertas} == {Semaforo.AMARILLO, Semaforo.ROJO}
    assert calcular_semaforo(alertas) == Semaforo.ROJO


def test_ag04_estado_tras_optimizar() -> None:
    alerta = evaluar_alertas_ruta(_ruta(ocupacion_pct=40.0), REGLAS_INDUSTRIALES)[0]

    con_alertas = evaluar_resultado_optimizacion([alerta], 2)
    sin_alertas = evaluar_resultado_optimizacion([], 2)

    assert con_alertas.estado == EstadoAgente.REGLA_NO_CUMPLIBLE
    assert sin_alertas.estado == EstadoAgente.COMPLETO
    assert puede_optimizar(con_alertas)
    assert puede_optimizar(sin_alertas)


def test_ag04_infactibilidad_del_motor_es_alerta_roja(cliente_api: TestClient) -> None:
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = UUID(crear_escenario_chalco(cliente_api, encabezados))
    contenedor = cliente_api.app.state.contenedor
    revision = ServicioRevisionOptimizacion(
        repositorio=contenedor.repositorio,
        servicio_plantillas=contenedor.servicio_plantillas,
        servicio_optimizacion=OptimizadorInfactible(),
        almacen_sesiones=AlmacenSesionesAgente(),
    )
    escenario = contenedor.repositorio.obtener_escenario(escenario_id)

    mensaje = revision.optimizar(escenario, USUARIO_PLANEADOR)
    resultado = revision.evaluar(escenario)

    assert "reglas duras" in mensaje
    assert resultado is not None
    assert resultado.estado == EstadoAgente.REGLA_NO_CUMPLIBLE
    assert resultado.alertas[0].regla == ReglaPlantilla.OPTIMIZACION_INFACTIBLE
    assert resultado.alertas[0].semaforo == Semaforo.ROJO
    assert "49 pasajeros" in alerta_por_infactibilidad(_error_infactible()).mensaje


def _preparar_chat_listo(cliente_api: TestClient) -> tuple[dict[str, str], str]:
    instalar_agente(cliente_api, transporte_sin_red())
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    cargar_padron_chalco(cliente_api, encabezados, escenario_id)
    for mensaje in ("TPL-IND-01", "menos costo", "usa la colonia", "excluyelo", "excluyelo"):
        conversar(cliente_api, encabezados, escenario_id, {"message": mensaje})
    return encabezados, escenario_id


def test_ag04_chat_optimiza_y_avisa_reglas_no_cumplibles(cliente_api: TestClient) -> None:
    encabezados, escenario_id = _preparar_chat_listo(cliente_api)

    respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": "optimiza"})

    assert respuesta["intent"] == "CONFIRMAR"
    assert respuesta["agent_state"] == "REGLA_NO_CUMPLIBLE"
    assert respuesta["traffic_light"] == "AMARILLO"
    reglas = {alerta["rule"] for alerta in respuesta["rule_alerts"]}
    assert "TIEMPO_MAXIMO_A_BORDO" in reglas
    assert all(alerta["requires_supervisor_exception"] for alerta in respuesta["rule_alerts"])
    assert "SUPERVISOR" in respuesta["assistant_message"]

    explicacion = conversar(
        cliente_api, encabezados, escenario_id, {"message": "¿por qué esa ruta?"}
    )
    assert explicacion["intent"] == "PREGUNTAR_POR_QUE"
    assert "RUTA-OPT-01" in explicacion["assistant_message"]
    assert "OR-Tools" in explicacion["assistant_message"]


def test_ag04_no_optimiza_si_faltan_datos(cliente_api: TestClient) -> None:
    instalar_agente(cliente_api, transporte_sin_red())
    encabezados = obtener_encabezados_rol(cliente_api, "PLANEADOR", "planeador.cdmx")
    escenario_id = crear_escenario_chalco(cliente_api, encabezados)
    cargar_padron_chalco(cliente_api, encabezados, escenario_id)

    respuesta = conversar(cliente_api, encabezados, escenario_id, {"message": "optimiza"})

    assert "Antes de optimizar" in respuesta["assistant_message"]
    assert respuesta["agent_state"] == "FALTA_DATO_SERVICIO"
    assert respuesta["traffic_light"] is None
    contenedor = cliente_api.app.state.contenedor
    assert contenedor.repositorio.listar_rutas_escenario(UUID(escenario_id)) == []
