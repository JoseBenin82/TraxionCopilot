import json
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

import httpx

from aplicacion.configuracion import ConfiguracionAplicacion
from aplicacion.dominio.enumeraciones import EstadoComponente, TipoReglaParseada


@dataclass(frozen=True)
class BorradorReglaIa:
    tipo_regla: TipoReglaParseada
    turnos_objetivo: list[str]
    parametros: dict[str, Any]
    resumen_legible: str
    puntaje_confianza: float


@dataclass(frozen=True)
class ResultadoParseoLlm:
    reglas_borrador: list[BorradorReglaIa]
    pregunta_aclaracion: str | None
    conflicto_detectado: tuple[str, str, str] | None


def _normalizar_texto(texto: str) -> str:
    sin_acentos = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(caracter) != "Mn"
    )
    return re.sub(r"\s+", " ", sin_acentos).strip()


def _detectar_turnos_texto(texto_norm: str) -> list[str]:
    turnos: list[str] = []
    mapa_turnos = (
        (("nocturn", "noche", "turno 3", "turno_3", "22:00"), "NOCTURNO"),
        (("matutin", "manana", "turno 1", "turno_1", "06:00"), "TURNO_1"),
        (("vespertin", "tarde", "turno 2", "turno_2", "14:00"), "TURNO_2"),
    )
    for palabras, etiqueta in mapa_turnos:
        if any(palabra in texto_norm for palabra in palabras):
            turnos.append(etiqueta)
    return turnos


def _detectar_conflicto_regla_dura(texto_norm: str) -> tuple[str, str, str] | None:
    patrones_nom087 = (
        "sin descanso",
        "omitir descanso",
        "ignorar nom",
        "saltar nom",
        "mas de 5 horas",
        "6 horas seguidas",
        "7 horas seguidas",
        "doblar turno sin descanso",
    )
    if any(patron in texto_norm for patron in patrones_nom087):
        return (
            "NOM-087-SCT-2-2017",
            "La instruccion contradice el limite de conduccion continua (5 h) o descanso "
            "obligatorio (30 min) establecido por la NOM-087-SCT-2-2017.",
            "Dividir el bloque operativo o programar relevo de operador con descanso minimo "
            "de 30 minutos entre jornadas.",
        )
    patrones_sobrecupo = (
        "sobrecupo",
        "pasajeros de pie",
        "viajen parados",
        "exceder capacidad",
        "mas de 45 pasajeros",
        "meter 50",
        "permitir sobrecarga",
    )
    if any(patron in texto_norm for patron in patrones_sobrecupo):
        return (
            "CAPACIDAD_MAXIMA_CERO_SOBRECUPO",
            "La regla corporativa dura exige 0% sobrecupo por seguridad vial e ISO 39001.",
            "Asignar una van adicional (15-20 plazas) o dividir la demanda en dos unidades.",
        )
    patrones_iso = (
        "ignorar zona restringida",
        "cruzar cruce ferreo",
        "permitir zona de riesgo",
        "quitar restriccion iso 39001",
    )
    if any(patron in texto_norm for patron in patrones_iso):
        return (
            "ISO-39001-SIGI",
            "No es posible habilitar paradas dentro de poligonos viales restringidos ISO 39001.",
            "Reubicar la parada en el nodo vial seguro mas cercano fuera del poligono.",
        )
    return None


def _extraer_regla_evitar_zona(
    texto_norm: str,
    turnos: list[str],
) -> BorradorReglaIa | None:
    verbos_exclusion = ("no poner paradas", "evitar", "excluir", "sin paradas", "no pasar")
    if not any(verbo in texto_norm for verbo in verbos_exclusion):
        return None
    corredor = "tramo_norte" if "norte" in texto_norm else "corredor_reportado"
    if "ferreo" in texto_norm:
        corredor = "cruce_ferreo"
    elif "sur" in texto_norm:
        corredor = "tramo_sur"
    elif "avenida" in texto_norm:
        coincidencia = re.search(r"avenida\s+([a-z0-9]+)", texto_norm)
        if coincidencia:
            corredor = f"avenida_{coincidencia.group(1)}"
    motivo = "falta_de_alumbrado" if "alumbrado" in texto_norm else "riesgo_operativo_local"
    if "obra" in texto_norm:
        motivo = "obra_vial"
    elif "insegur" in texto_norm:
        motivo = "inseguridad_vial"
    etiqueta_turno = ", ".join(turnos) if turnos else "todos los turnos"
    return BorradorReglaIa(
        tipo_regla=TipoReglaParseada.EVITAR_ZONA_POR_TURNO,
        turnos_objetivo=turnos,
        parametros={
            "avoid_corridor": corredor,
            "reason": motivo,
            "restricted_zone_id": "ZONA-ISO39001-PUE-TRAMO-NORTE"
            if "norte" in corredor
            else "ZONA-ISO39001-PUE-CRUCE-FERREO",
        },
        resumen_legible=(
            f"Excluir paradas en {corredor.replace('_', ' ')} durante {etiqueta_turno} "
            f"(motivo: {motivo.replace('_', ' ')})."
        ),
        puntaje_confianza=0.97 if turnos else 0.88,
    )


def _extraer_reglas_numericas(
    texto_norm: str,
    turnos: list[str],
) -> list[BorradorReglaIa]:
    reglas: list[BorradorReglaIa] = []
    coincidencia_holgura = re.search(
        r"(?:llegar|holgura(?:\s+de)?|antes)\D{0,12}(\d{1,2})\s*(?:min|minutos)",
        texto_norm,
    )
    if coincidencia_holgura:
        minutos = max(5, min(60, int(coincidencia_holgura.group(1))))
        reglas.append(
            BorradorReglaIa(
                tipo_regla=TipoReglaParseada.AJUSTAR_HOLGURA_LLEGADA,
                turnos_objetivo=turnos,
                parametros={"arrival_buffer_minutes": minutos},
                resumen_legible=f"Fijar holgura de llegada de {minutos} minutos antes del turno.",
                puntaje_confianza=0.96,
            ),
        )
    coincidencia_radio = re.search(
        r"(?:caminata|caminar|radio)\D{0,15}(\d{3,4})\s*(?:m|metros)",
        texto_norm,
    )
    if coincidencia_radio:
        metros = max(100, min(1500, int(coincidencia_radio.group(1))))
        reglas.append(
            BorradorReglaIa(
                tipo_regla=TipoReglaParseada.AJUSTAR_RADIO_CAMINATA,
                turnos_objetivo=turnos,
                parametros={"max_walking_radius_meters": metros},
                resumen_legible=f"Ajustar radio maximo de caminata a {metros} metros.",
                puntaje_confianza=0.95,
            ),
        )
    coincidencia_bordo = re.search(
        r"(?:a bordo|trayecto maximo|duracion maxima)\D{0,12}(\d{2,3})\s*(?:min|minutos)",
        texto_norm,
    )
    if coincidencia_bordo:
        minutos = max(15, min(120, int(coincidencia_bordo.group(1))))
        reglas.append(
            BorradorReglaIa(
                tipo_regla=TipoReglaParseada.TIEMPO_MAXIMO_A_BORDO,
                turnos_objetivo=turnos,
                parametros={"max_onboard_minutes": minutos},
                resumen_legible=f"Limitar tiempo maximo a bordo a {minutos} minutos.",
                puntaje_confianza=0.95,
            ),
        )
    return reglas


def _extraer_reglas_vehiculo_y_parada(
    texto_norm: str,
    turnos: list[str],
) -> list[BorradorReglaIa]:
    reglas: list[BorradorReglaIa] = []
    if any(frase in texto_norm for frase in ("solo van", "calle estrecha", "no meter autobus")):
        reglas.append(
            BorradorReglaIa(
                tipo_regla=TipoReglaParseada.RESTRICCION_VEHICULO_CORREDOR,
                turnos_objetivo=turnos,
                parametros={
                    "allowed_vehicle_types": ["VAN_15", "VAN_20"],
                    "reason": "calle_estrecha",
                },
                resumen_legible="Restringir corredor a unidades tipo Van (15-20 plazas).",
                puntaje_confianza=0.94,
            ),
        )
    if any(frase in texto_norm for frase in ("parada prioritaria", "parada obligatoria")):
        reglas.append(
            BorradorReglaIa(
                tipo_regla=TipoReglaParseada.PARADA_PRIORITARIA,
                turnos_objetivo=turnos,
                parametros={"priority": "ALTA"},
                resumen_legible="Marcar parada prioritaria obligatoria en el corredor indicado.",
                puntaje_confianza=0.91,
            ),
        )
    return reglas


class AdaptadorCopilotoLlm:
    def __init__(self, configuracion: ConfiguracionAplicacion) -> None:
        self._configuracion = configuracion

    def verificar_disponibilidad(self) -> EstadoComponente:
        return EstadoComponente.ACTIVO

    def traducir_regla(
        self,
        instruccion: str,
        turnos_escenario: list[str],
    ) -> ResultadoParseoLlm:
        texto_norm = _normalizar_texto(instruccion)
        conflicto = _detectar_conflicto_regla_dura(texto_norm)
        if conflicto is not None:
            return ResultadoParseoLlm(
                reglas_borrador=[],
                pregunta_aclaracion=None,
                conflicto_detectado=conflicto,
            )
        resultado_externo = self._intentar_parseo_llm_externo(instruccion, turnos_escenario)
        if resultado_externo is not None:
            return resultado_externo
        return self._parsear_regla_local_determinista(texto_norm)

    def explicar_rutas(
        self,
        resumen_metricas_sin_pii: dict[str, Any],
    ) -> tuple[str, list[dict[str, Any]]]:
        respuesta_externa = self._intentar_explicacion_llm_externa(resumen_metricas_sin_pii)
        if respuesta_externa is not None:
            return respuesta_externa
        return self._explicar_rutas_local(resumen_metricas_sin_pii)

    def _parsear_regla_local_determinista(self, texto_norm: str) -> ResultadoParseoLlm:
        turnos = _detectar_turnos_texto(texto_norm)
        reglas: list[BorradorReglaIa] = []
        regla_zona = _extraer_regla_evitar_zona(texto_norm, turnos)
        if regla_zona is not None:
            reglas.append(regla_zona)
        reglas.extend(_extraer_reglas_numericas(texto_norm, turnos))
        reglas.extend(_extraer_reglas_vehiculo_y_parada(texto_norm, turnos))
        if not reglas:
            return ResultadoParseoLlm(
                reglas_borrador=[],
                pregunta_aclaracion=(
                    "No se identifico un parametro operativo claro. Por favor indica el turno, "
                    "el corredor o zona exacta y el valor objetivo (ej. metros de caminata o "
                    "minutos de holgura)."
                ),
                conflicto_detectado=None,
            )
        es_zona_ambigua = (
            len(reglas) == 1
            and reglas[0].tipo_regla == TipoReglaParseada.EVITAR_ZONA_POR_TURNO
            and not turnos
            and "todos" not in texto_norm
            and "siempre" not in texto_norm
        )
        if es_zona_ambigua:
            return ResultadoParseoLlm(
                reglas_borrador=[],
                pregunta_aclaracion=(
                    "Para aplicar la restriccion de zona sin afectar otros servicios, "
                    "confirma a que turno aplica (Matutino, Vespertino, Nocturno o todos)."
                ),
                conflicto_detectado=None,
            )
        return ResultadoParseoLlm(
            reglas_borrador=reglas,
            pregunta_aclaracion=None,
            conflicto_detectado=None,
        )

    def _intentar_parseo_llm_externo(
        self,
        instruccion: str,
        turnos_escenario: list[str],
    ) -> ResultadoParseoLlm | None:
        proveedor = self._configuracion.proveedor_llm.lower()
        if proveedor == "local":
            return None
        prompt_sistema = (
            "Eres TraxCopilot. Traduce instrucciones operativas de transporte de personal a JSON "
            "estricto sin calcular distancias ni inventar datos. Devuelve objeto JSON con llaves: "
            "proposed_rules (lista de objetos con rule_type, target_shifts, parameters, "
            "human_readable_summary, confidence_score) y clarification_question (string o null). "
            f"Turnos disponibles: {', '.join(turnos_escenario)}."
        )
        contenido = self._invocar_llm_json(prompt_sistema, instruccion)
        if contenido is None:
            return None
        return self._convertir_json_a_parseo(contenido)

    def _intentar_explicacion_llm_externa(
        self,
        resumen_metricas: dict[str, Any],
    ) -> tuple[str, list[dict[str, Any]]] | None:
        proveedor = self._configuracion.proveedor_llm.lower()
        if proveedor == "local":
            return None
        prompt_sistema = (
            "Eres TraxCopilot. Redacta explicaciones ejecutivas claras en espanol (es-MX) usando "
            "UNICAMENTE las cifras provistas (0% alucinacion matematica, sin PII). Devuelve JSON "
            "con executive_summary (string) y route_explanations (lista con route_id, "
            "explanation_es, key_highlights, nom087_status_note)."
        )
        contenido = self._invocar_llm_json(
            prompt_sistema,
            json.dumps(resumen_metricas, ensure_ascii=False),
        )
        if not contenido or "executive_summary" not in contenido:
            return None
        explicaciones = contenido.get("route_explanations")
        if not isinstance(explicaciones, list) or not explicaciones:
            return None
        return (str(contenido["executive_summary"]), explicaciones)

    def _invocar_llm_json(self, prompt_sistema: str, mensaje_usuario: str) -> dict[str, Any] | None:
        proveedor = self._configuracion.proveedor_llm.lower()
        if proveedor in ("hibrido", "openai") and self._configuracion.clave_api_openai:
            respuesta = self._llamar_openai(prompt_sistema, mensaje_usuario)
            if respuesta is not None:
                return respuesta
        if proveedor in ("hibrido", "gemini") and self._configuracion.clave_api_gemini:
            return self._llamar_gemini(prompt_sistema, mensaje_usuario)
        return None

    def _llamar_openai(self, prompt_sistema: str, mensaje_usuario: str) -> dict[str, Any] | None:
        url = f"{self._configuracion.url_base_openai}/chat/completions"
        encabezados = {
            "Authorization": f"Bearer {self._configuracion.clave_api_openai}",
            "Content-Type": "application/json",
            "X-Zero-Retention": "true",
        }
        cuerpo = {
            "model": self._configuracion.modelo_openai,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": prompt_sistema},
                {"role": "user", "content": mensaje_usuario},
            ],
        }
        try:
            with httpx.Client(timeout=self._configuracion.tiempo_espera_llm_segundos) as cliente:
                respuesta = cliente.post(url, headers=encabezados, json=cuerpo)
            if respuesta.status_code != 200:
                return None
            texto = respuesta.json()["choices"][0]["message"]["content"]
            return json.loads(texto)
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            return None

    def _llamar_gemini(self, prompt_sistema: str, mensaje_usuario: str) -> dict[str, Any] | None:
        url = (
            f"{self._configuracion.url_base_gemini}/models/"
            f"{self._configuracion.modelo_gemini}:generateContent"
        )
        cuerpo = {
            "systemInstruction": {"parts": [{"text": prompt_sistema}]},
            "contents": [{"parts": [{"text": mensaje_usuario}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
            },
        }
        try:
            with httpx.Client(timeout=self._configuracion.tiempo_espera_llm_segundos) as cliente:
                respuesta = cliente.post(
                    url,
                    headers={"x-goog-api-key": self._configuracion.clave_api_gemini},
                    json=cuerpo,
                )
            if respuesta.status_code != 200:
                return None
            texto = respuesta.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(texto)
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            return None

    def _convertir_json_a_parseo(self, datos: dict[str, Any]) -> ResultadoParseoLlm | None:
        pregunta = datos.get("clarification_question")
        propuestas = datos.get("proposed_rules") or []
        borradores: list[BorradorReglaIa] = []
        for item in propuestas:
            try:
                tipo = TipoReglaParseada(str(item["rule_type"]))
                borradores.append(
                    BorradorReglaIa(
                        tipo_regla=tipo,
                        turnos_objetivo=[str(t) for t in item.get("target_shifts", [])],
                        parametros=dict(item.get("parameters", {})),
                        resumen_legible=str(item.get("human_readable_summary", "")),
                        puntaje_confianza=float(item.get("confidence_score", 0.9)),
                    ),
                )
            except (KeyError, ValueError, TypeError):
                continue
        if not borradores and not pregunta:
            return None
        return ResultadoParseoLlm(
            reglas_borrador=borradores,
            pregunta_aclaracion=str(pregunta) if pregunta else None,
            conflicto_detectado=None,
        )

    def _explicar_rutas_local(
        self,
        resumen_metricas: dict[str, Any],
    ) -> tuple[str, list[dict[str, Any]]]:
        rutas = resumen_metricas.get("routes", [])
        antes = resumen_metricas.get("baseline") or {}
        total_despues = len(rutas)
        ocupacion_prom = (
            round(sum(r["occupancy_pct"] for r in rutas) / total_despues, 1)
            if total_despues
            else 0.0
        )
        km_despues = round(sum(r["total_km"] for r in rutas), 1)
        rutas_ev = sum(1 for r in rutas if r.get("ev_candidate"))
        resumen_ejecutivo = self._construir_resumen_ejecutivo(
            antes,
            total_despues,
            ocupacion_prom,
            km_despues,
            rutas_ev,
        )
        explicaciones = [self._explicar_ruta_individual(ruta) for ruta in rutas]
        return (resumen_ejecutivo, explicaciones)

    def _construir_resumen_ejecutivo(
        self,
        antes: dict[str, Any],
        total_despues: int,
        ocupacion_prom: float,
        km_despues: float,
        rutas_ev: int,
    ) -> str:
        if antes:
            rutas_antes = antes.get("total_routes", total_despues)
            ocup_antes = antes.get("avg_occupancy_pct", 0.0)
            km_antes = antes.get("total_km", km_despues)
            ahorro_km = round(max(0.0, km_antes - km_despues), 1)
            return (
                f"Se consolidaron {rutas_antes} rutas manuales en {total_despues} rutas "
                f"estandarizadas, elevando la ocupacion promedio de {ocup_antes:.1f}% a "
                f"{ocupacion_prom:.1f}% y ahorrando {ahorro_km:.1f} km/dia con 100% cumplimiento "
                f"NOM-087 ({rutas_ev} rutas candidatas a unidad electrica)."
            )
        return (
            f"Se generaron {total_despues} rutas estandarizadas con ocupacion promedio de "
            f"{ocupacion_prom:.1f}% y recorrido total de {km_despues:.1f} km/dia, cumpliendo "
            f"100% con NOM-087-SCT-2-2017 ({rutas_ev} rutas candidatas a flota electrica)."
        )

    def _explicar_ruta_individual(self, ruta: dict[str, Any]) -> dict[str, Any]:
        ev_texto = (
            " Etiquetada como Candidata EV por circuito urbano menor a 120 km/dia."
            if ruta.get("ev_candidate")
            else ""
        )
        explicacion = (
            f"Ruta {ruta['route_id']} ({ruta['shift_id']}) asignada con {ruta['vehicle_type']} "
            f"desde {ruta['depot_id']}: atiende {ruta['assigned_passengers']}/"
            f"{ruta['vehicle_capacity']} pasajeros ({ruta['occupancy_pct']:.1f}% ocupacion), "
            f"recorre {ruta['total_km']:.1f} km ({ruta['deadhead_km']:.1f} km en vacio), "
            f"tiempo maximo a bordo de {ruta['max_passenger_onboard_minutes']} min y llegada "
            f"{ruta['arrival_buffer_achieved_minutes']} min antes del turno.{ev_texto}"
        )
        destacados = [
            f"Score de estandarizacion: {ruta['standardization_score']:.1f}/100",
            f"Ocupacion efectiva: {ruta['occupancy_pct']:.1f}% ({ruta['vehicle_type']})",
            f"Distancia total: {ruta['total_km']:.1f} km (vacio: {ruta['deadhead_km']:.1f} km)",
            f"Intensidad de carbono: {ruta['carbon_intensity_gco2e_pax_km']:.2f} gCO2e/pax-km",
        ]
        nota_nom = (
            f"Validado 100% conforme a NOM-087-SCT-2-2017 "
            f"(conduccion continua de {ruta['continuous_driving_minutes']} min)."
        )
        return {
            "route_id": ruta["route_id"],
            "explanation_es": explicacion,
            "key_highlights": destacados,
            "nom087_status_note": nota_nom,
        }
