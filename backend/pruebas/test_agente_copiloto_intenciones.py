"""Pruebas AG-08: clasificador local de intenciones del planeador (arquitectura LongBot).

No usa red ni claves de API: el modelo se entrena en memoria con random_state fijo.
"""

import pytest
from aplicacion.esquemas.agente_copiloto import IntencionPlaneador, PrioridadServicio
from aplicacion.servicios.agente_copiloto.capa_datos import (
    FRASES_POR_INTENCION,
    INTENCIONES_SOLO_POR_REGLA,
    MENSAJE_ACLARACION,
    obtener_datos_entrenamiento,
)
from aplicacion.servicios.agente_copiloto.capa_inteligencia import RedNeuronalIntenciones
from aplicacion.servicios.agente_copiloto.capa_procesamiento import (
    ProcesadorTexto,
    normalizar_texto,
)
from aplicacion.servicios.agente_copiloto.capa_respuesta import (
    FuenteInterpretacion,
    InterpreteMensajes,
    obtener_interprete_entrenado,
    redactar_mensaje_base,
)
from scipy.sparse import spmatrix

CONFIANZA_BAJA_SIMULADA = 0.42


class RedNeuronalDudosa(RedNeuronalIntenciones):
    def predecir(self, vector: spmatrix) -> tuple[str, float]:
        return (IntencionPlaneador.USAR_COLONIA.value, CONFIANZA_BAJA_SIMULADA)


@pytest.fixture(scope="module")
def interprete() -> InterpreteMensajes:
    return obtener_interprete_entrenado()


def test_ag08_normaliza_acentos_signos_y_mayusculas() -> None:
    assert normalizar_texto("  ¿Sácalo de la LISTA?  ") == "sacalo de la lista"


def test_ag08_datos_cubren_todas_las_intenciones_con_aumento() -> None:
    etiquetas = {etiqueta for _, etiqueta in obtener_datos_entrenamiento()}
    intenciones_entrenables = {
        intencion.value
        for intencion in IntencionPlaneador
        if intencion != IntencionPlaneador.DESCONOCIDA
        and intencion not in INTENCIONES_SOLO_POR_REGLA
    }

    assert etiquetas == intenciones_entrenables
    assert len(obtener_datos_entrenamiento()) == 5 * sum(
        len(frases) for frases in FRASES_POR_INTENCION.values()
    )


@pytest.mark.parametrize(
    ("mensaje", "intencion_esperada"),
    [
        ("usa la colonia", IntencionPlaneador.USAR_COLONIA),
        ("Sácalo de la lista", IntencionPlaneador.EXCLUIR_REGISTRO),
        ("la entrada es a las 6", IntencionPlaneador.RESPONDER_DATO_SERVICIO),
        ("¿Qué falta?", IntencionPlaneador.PREGUNTAR_ESTADO),
        ("¿Por qué esa ruta?", IntencionPlaneador.PREGUNTAR_POR_QUE),
        ("sí, adelante", IntencionPlaneador.CONFIRMAR),
        ("no, cancela", IntencionPlaneador.CANCELAR),
        ("hola", IntencionPlaneador.SALUDO),
        ("ayuda", IntencionPlaneador.AYUDA),
        ("te paso la dirección", IntencionPlaneador.DAR_DIRECCION),
    ],
)
def test_ag08_clasifica_frases_del_planeador(
    interprete: InterpreteMensajes,
    mensaje: str,
    intencion_esperada: IntencionPlaneador,
) -> None:
    interpretacion = interprete.interpretar(mensaje)

    assert interpretacion.intencion == intencion_esperada
    assert interpretacion.confianza >= 0.6


@pytest.mark.parametrize(
    ("mensaje", "intencion_esperada"),
    [
        ("mejor usa su colonia", IntencionPlaneador.USAR_COLONIA),
        ("quítalo de la lista por favor", IntencionPlaneador.EXCLUIR_REGISTRO),
        ("¿qué nos falta?", IntencionPlaneador.PREGUNTAR_ESTADO),
        ("por qué esa ruta tarda tanto", IntencionPlaneador.PREGUNTAR_POR_QUE),
        ("pon la zona aproximada", IntencionPlaneador.USAR_COLONIA),
        ("prefiero que sea lo más barato", IntencionPlaneador.RESPONDER_DATO_SERVICIO),
    ],
)
def test_ag08_generaliza_a_frases_no_vistas(
    interprete: InterpreteMensajes,
    mensaje: str,
    intencion_esperada: IntencionPlaneador,
) -> None:
    assert interprete.interpretar(mensaje).intencion == intencion_esperada


@pytest.mark.parametrize(
    ("mensaje", "intencion_esperada"),
    [
        ("excluye la fila 52", IntencionPlaneador.EXCLUIR_REGISTRO),
        ("vive en calle Hidalgo 25", IntencionPlaneador.DAR_DIRECCION),
        ("entran a las 6:30 am", IntencionPlaneador.RESPONDER_DATO_SERVICIO),
        ("TPL-IND-01", IntencionPlaneador.RESPONDER_DATO_SERVICIO),
    ],
)
def test_ag08_reglas_inequivocas_van_antes_que_la_red(
    interprete: InterpreteMensajes,
    mensaje: str,
    intencion_esperada: IntencionPlaneador,
) -> None:
    interpretacion = interprete.interpretar(mensaje)

    assert interpretacion.intencion == intencion_esperada
    assert interpretacion.fuente == FuenteInterpretacion.REGLA
    assert interpretacion.confianza == 1.0


def test_ag08_extrae_entidades_del_mensaje(interprete: InterpreteMensajes) -> None:
    con_fila = interprete.interpretar("con la colonia está bien para la fila 51")
    con_hora = interprete.interpretar("la entrada es a las 6")
    con_prioridad = interprete.interpretar("menos tiempo a bordo")
    con_colonia = interprete.interpretar("ubícalo en Chalco Centro")

    assert (con_fila.intencion, con_fila.numero_fila) == (IntencionPlaneador.USAR_COLONIA, 51)
    assert con_hora.hora_entrada == "06:00"
    assert con_prioridad.prioridad == PrioridadServicio.MENOS_TIEMPO_A_BORDO
    assert con_colonia.colonia == "Chalco Centro"


@pytest.mark.parametrize(
    "mensaje",
    ["la tienda de la esquina", "el perro come pizza", "asdf qwer", "", "fila 51"],
)
def test_ag08_no_adivina_sin_vocabulario_conocido(
    interprete: InterpreteMensajes,
    mensaje: str,
) -> None:
    interpretacion = interprete.interpretar(mensaje)

    assert interpretacion.intencion == IntencionPlaneador.DESCONOCIDA
    assert interpretacion.confianza == 0.0
    assert interpretacion.requiere_aclaracion
    assert redactar_mensaje_base(interpretacion) == MENSAJE_ACLARACION


def test_ag08_confianza_bajo_umbral_pide_aclaracion() -> None:
    interprete_dudoso = InterpreteMensajes(ProcesadorTexto(), RedNeuronalDudosa())
    interprete_dudoso.entrenar()

    interpretacion = interprete_dudoso.interpretar("usa la colonia")

    assert interpretacion.intencion == IntencionPlaneador.DESCONOCIDA
    assert interpretacion.confianza == CONFIANZA_BAJA_SIMULADA
    assert interpretacion.fuente == FuenteInterpretacion.RED_NEURONAL
    assert redactar_mensaje_base(interpretacion) == MENSAJE_ACLARACION


def test_ag08_clasificacion_es_reproducible() -> None:
    otro_interprete = InterpreteMensajes(ProcesadorTexto(), RedNeuronalIntenciones())
    otro_interprete.entrenar()

    primera = obtener_interprete_entrenado().interpretar("mejor usa su colonia")
    segunda = otro_interprete.interpretar("mejor usa su colonia")

    assert (primera.intencion, primera.confianza) == (segunda.intencion, segunda.confianza)


def test_ag08_mensajes_base_de_plantilla(interprete: InterpreteMensajes) -> None:
    assert "Agente Copiloto" in redactar_mensaje_base(interprete.interpretar("hola"))
    assert "colonia" in redactar_mensaje_base(interprete.interpretar("ayuda"))
    assert redactar_mensaje_base(interprete.interpretar("¿Qué falta?")) is None
