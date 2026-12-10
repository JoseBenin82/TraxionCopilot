from aplicacion.esquemas.agente_copiloto import IntencionPlaneador

# Intenciones que se detectan solo por reglas de palabras clave, sin entrenar la red.
INTENCIONES_SOLO_POR_REGLA: frozenset[IntencionPlaneador] = frozenset(
    {IntencionPlaneador.PREGUNTAR_IMPACTO},
)

FRASES_POR_INTENCION: dict[IntencionPlaneador, tuple[str, ...]] = {
    IntencionPlaneador.DAR_DIRECCION: (
        "te paso la direccion",
        "aqui esta la direccion",
        "la direccion es",
        "escribo la direccion",
        "quiero escribir la direccion",
        "tengo la direccion exacta",
        "voy a dar la direccion",
        "anota esta direccion",
        "vive en la calle",
        "su casa esta en la avenida",
        "su domicilio es",
        "es en la calle",
        "ya tengo su direccion",
        "capturo la direccion completa",
    ),
    IntencionPlaneador.USAR_COLONIA: (
        "usa la colonia",
        "usa la colonia de referencia",
        "ubicalo en su colonia",
        "con la colonia basta",
        "toma la colonia",
        "ponlo en el centro de la colonia",
        "usa la ubicacion aproximada",
        "dejalo con la colonia",
        "asignalo por colonia",
        "aproximalo con la colonia",
        "usa la zona",
        "con la zona esta bien",
        "la ubicacion aproximada esta bien",
        "usa la referencia que trae",
    ),
    IntencionPlaneador.EXCLUIR_REGISTRO: (
        "sacalo de la lista",
        "quitalo",
        "excluyelo",
        "no lo incluyas",
        "dejalo fuera",
        "eliminalo de la ruta",
        "borra ese registro",
        "quita ese registro",
        "que no viaje",
        "mandalo a pendientes",
        "pasalo al coordinador",
        "omitelo",
        "descartalo",
        "no lo tomes en cuenta",
        "sacalo",
    ),
    IntencionPlaneador.RESPONDER_DATO_SERVICIO: (
        "la entrada es a las 6",
        "entran a las 6 de la manana",
        "el turno empieza a las 7",
        "la hora de entrada es 6",
        "prioriza menos costo",
        "prefiero menos tiempo a bordo",
        "lo mas barato",
        "que lleguen rapido",
        "menos costo",
        "queremos ahorrar",
        "hay que ahorrar costos",
        "menos tiempo a bordo",
        "hay 4 vans y 2 autobuses",
        "tenemos vans de 15 y autobuses de 40",
        "la planta es cuautitlan izcalli",
        "usa la plantilla industrial",
        "es servicio de planta industrial",
    ),
    IntencionPlaneador.PREGUNTAR_ESTADO: (
        "que falta",
        "que mas necesitas",
        "como vamos",
        "cuantos pendientes hay",
        "ya esta listo",
        "ya puedo optimizar",
        "que registros faltan",
        "en que paso vamos",
        "estado",
        "que hace falta",
        "falta algo",
        "dame un resumen",
        "cuales estan pendientes",
    ),
    IntencionPlaneador.PREGUNTAR_POR_QUE: (
        "por que esa ruta",
        "por que tarda tanto",
        "por que hay dos unidades",
        "explicame la ruta",
        "por que esa parada",
        "por que no cumple",
        "por que excede el tiempo",
        "explica la decision",
        "por que se eligio el autobus",
        "a que se debe",
        "cual es la razon",
        "por que asi",
    ),
    IntencionPlaneador.CONFIRMAR: (
        "si",
        "si claro",
        "de acuerdo",
        "confirmo",
        "adelante",
        "ok",
        "esta bien",
        "correcto",
        "dale",
        "procede",
        "va",
        "perfecto",
        "optimiza",
        "hazlo",
    ),
    IntencionPlaneador.CANCELAR: (
        "no",
        "cancela",
        "cancelar",
        "detente",
        "espera",
        "mejor no",
        "olvidalo",
        "regresa",
        "no gracias",
        "alto",
        "deten el proceso",
        "todavia no",
    ),
    IntencionPlaneador.SALUDO: (
        "hola",
        "buenos dias",
        "buenas tardes",
        "buenas noches",
        "que tal",
        "hey",
        "saludos",
        "buen dia",
        "hola copiloto",
        "que onda",
    ),
    IntencionPlaneador.AYUDA: (
        "ayuda",
        "que puedes hacer",
        "como funciona",
        "como te uso",
        "instrucciones",
        "no entiendo",
        "que opciones tengo",
        "menu",
        "necesito ayuda",
        "explicame como usarte",
    ),
}

PREFIJOS_AUMENTO: tuple[str, ...] = ("oye ", "por favor ", "copiloto ", "ahora ")

MENSAJE_ACLARACION = (
    "No estoy seguro de haber entendido. Elige una opción con los botones o "
    "escríbelo de otra forma."
)

MENSAJES_BASE: dict[IntencionPlaneador, str] = {
    IntencionPlaneador.SALUDO: (
        "Hola, soy el Agente Copiloto. Antes de optimizar reviso que el servicio y el "
        "padrón estén completos; si falta algo, te pregunto en lugar de suponer."
    ),
    IntencionPlaneador.AYUDA: (
        "Puedo ayudarte con lo siguiente:\n"
        "- Revisar los datos del servicio: plantilla, planta destino, hora de entrada, "
        "flota y prioridad.\n"
        "- Resolver registros sin ubicación: escribir la dirección, usar la colonia de "
        "referencia o excluirlo para el coordinador.\n"
        "- Avisarte si alguna ruta no cumple una regla de la plantilla.\n"
        "- Darte costos, ahorro, CO2 y KPIs del tablero de impacto una vez optimizado.\n"
        'Pregúntame "¿qué falta?" en cualquier momento.'
    ),
    IntencionPlaneador.CANCELAR: "De acuerdo, no hago ningún cambio.",
}


def obtener_datos_entrenamiento() -> list[tuple[str, str]]:
    datos: list[tuple[str, str]] = []
    for intencion, frases in FRASES_POR_INTENCION.items():
        for frase in frases:
            datos.append((frase, intencion.value))
            datos.extend((prefijo + frase, intencion.value) for prefijo in PREFIJOS_AUMENTO)
    return datos
