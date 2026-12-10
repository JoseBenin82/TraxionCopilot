# Bitácora de uso de IA — Agente Copiloto conversacional y Caso Traxión

**Proyecto:** TraxCopilot · Bécalos Fundación Traxión Tech Challenge (DEV.F), Eje 1
**Módulo:** Agente Copiloto conversacional + Caso Traxión (Chalco → Cuautitlán Izcalli, 52 colaboradores)
**Autora del módulo:** Andrea Robles Hernández (rama `feature/agente-copiloto`, PR #1 a `master`)
**Equipo:** Andrea Robles Hernández, José Julio Rodríguez Benito (dueño del repositorio) y Ricardo Joel Aguilar Mejía
**Herramienta de IA:** Claude Code (modelo Claude Opus 5.5) dentro de VS Code
**Fecha:** 9 de diciembre de 2026

---

## 1. Cómo usamos la IA

La IA se usó como **asistente de programación**: propuso, escribió y probó código. Yo revisé cada paso, decidí qué se aceptaba y yo misma hice todos los commits.

Antes de escribir código fijé estas reglas:

1. **El archivo de reglas del dueño del repo (José) tiene prioridad.** Si algo choca con esas reglas, la IA debe seguirlas y avisarme.
2. **No modificar archivos de José sin preguntar primero,** explicando el cambio exacto.
3. **"El código decide; el LLM solo conversa".** El LLM no calcula rutas, distancias, tiempos ni coordenadas.
4. **Privacidad.** Nunca se envían datos personales al LLM (nombres, teléfonos, CURP, direcciones). Solo tokens, números de fila, turnos y colonias genéricas.
5. **No inventar cifras.** Los números de impacto salen del motor o del Informe Integrado 2025 de Traxión.
6. **Sin dependencias nuevas, sin Google Maps ni APIs de pago.**
7. **Trabajar paso a paso, con commits pequeños.** En cada paso la IA entrega comandos de prueba (`pytest`, `ruff`), un mensaje de commit sugerido y una explicación de qué hicimos y cómo funciona.

## 2. Prompt principal

> "Construye el Agente Copiloto conversacional y el Caso Traxión paso a paso, en commits pequeños. El archivo de reglas de José tiene prioridad; si algo choca, sigue las reglas y avísame. No modifiques archivos de José salvo lo mínimo para registrar mis módulos, y pregúntame antes. Nunca se envían datos personales al LLM. No hagas que el LLM calcule rutas, distancias, tiempos ni coordenadas. No agregues dependencias sin preguntarme. No inventes cifras de impacto. Respeta Ruff (líneas ≤ 100, complejidad ≤ 9) y la convención de nombres en español del repo. Si no sabes algo del código de José, pídeme el archivo; no lo inventes. Después de cada paso dame los comandos de PowerShell para probar y el mensaje de commit sugerido."

Junto con el prompt adjunté el archivo de reglas del repo (`Agents.md`), el chatbot LóngBot como referencia de arquitectura y los archivos del Caso Chalco.

## 3. Registro por paso

| Paso | Qué le pedí | Qué entregó la IA | Cómo lo verifiqué |
|---|---|---|---|
| 1 | Propuesta de diseño | Máquina de estados del agente, contrato de la API y plan de 7 pasos | Revisión contra los requisitos AG-01 a AG-08 |
| 2 | Esquemas y lógica pura (AG-01, AG-02) | Detección de las 3 filas incompletas del padrón y cuestionario de 6 datos del servicio que no vuelve a preguntar lo que ya sabe | `pytest` y `ruff check` |
| 2b | Clasificador de intenciones (AG-08) | 4 capas: reglas → TF-IDF + red neuronal MLP → umbral de confianza 0.6 → pedir aclaración | Pruebas con frases dentro y fuera del dominio |
| 3 | Resolver registros sin ubicación (AG-03) | Dirección vía Nominatim con respaldo, colonia aproximada con bandera de riesgo, o exclusión para el coordinador | Pruebas con un servidor Nominatim simulado y sin red |
| 4 | Endpoint del chat | `POST /scenarios/{id}/agent/chat` con control de roles (RBAC) | Prueba de punta a punta del Caso Chalco |
| 5 | Demo del jurado y reglas (AG-04, AG-05) | `POST /demo/caso-traxion` y semáforo por regla: ROJO = regla dura, AMARILLO = regla blanda | Pruebas de consistencia entre las cifras (no valores fijos) |
| 6 | Panel de chat en React (AG-06) | Componente, hook, esquemas zod y CSS propio | `npm run build` (incluye lint) y validación de los esquemas zod contra respuestas reales del backend |
| Extra | Costos y KPIs desde el chat | El agente lee el tablero de impacto del motor y solo da formato a sus cifras | Pruebas que comparan el texto del chat contra `GET /impact-dashboard` |
| Entrega | Abrir el PR | PR #1 a `master` con una descripción para los revisores | 127 pruebas, Ruff, ESLint y build limpios |

## 4. Lo que yo tuve que corregir o decidir

| # | Situación | Mi corrección o decisión | Resultado |
|---|---|---|---|
| 1 | Al inicio, la IA entregaba código sin explicar cómo funcionaba | Le pedí que al final de cada paso explicara qué hicimos y cómo funciona | Puedo explicar y defender cada parte ante el jurado |
| 2 | Los archivos del Caso Chalco no estaban en el repo | Decidí recrearlos a partir de los archivos que adjunté y trabajar con el repositorio en memoria | El dataset queda versionado y la prueba es reproducible |
| 3 | Para el agente había que tocar 2 archivos de José | Revisé y aprobé cada cambio antes de aplicarlo: conservar turno y colonia en filas rechazadas, y registrar la ruta del agente | Cambios mínimos, listados en el PR para su revisión |
| 4 | **La IA me dio un comando incorrecto para levantar el backend.** Apuntaba a una variable que no existe; la app se arma con una función y necesita `--factory`. Tampoco avisó que faltaban el `.env` y la base de datos PostGIS | Reporté que el servidor no respondía (ERR_CONNECTION_REFUSED) y exigí que lo dejara corriendo | Se corrigió el comando, se crearon los `.env` y, como Docker no arrancaba, se agregó un arranque con repositorio en memoria (`ejecutar_demo_memoria.py`) |
| 5 | El login fallaba porque el frontend corría en el puerto 5174 (el 5173 lo ocupaba otro proyecto) y el backend solo aceptaba el 5173 | Reporté con capturas que el panel no hacía nada | Se agregó el 5174 a la configuración local de CORS |
| 6 | El título de la app decía "TraxCopilot — LIPU by TRAXION" | Pedí dejar solo "TraxCopilot" | Cambiado en el encabezado y en la pestaña del navegador |
| 7 | El chat no respondía preguntas de costo ("¿cuánto cuesta la ruta?") | Pedí que respondiera costos y KPIs sin inventar cifras | Nueva intención por palabras clave que lee el tablero de impacto del motor |
| 8 | Había cambios en archivos de José que él no conocía | Pedí una tabla de dudas para José en lugar de decidir por él | 13 preguntas documentadas y 6 puntos de revisión en el PR |

**Lección principal:** que las pruebas pasen no garantiza que la aplicación arranque. Las 112 pruebas pasaban con un repositorio en memoria, pero el servidor real no levantaba. Desde entonces, cada entrega se verifica también con la aplicación corriendo.

## 5. Errores que la IA detectó y corrigió sola (revisados por mí)

- **Afirmación sin respaldo:** escribió que el motor "llena primero las unidades de mayor capacidad", lo cual no aparece en el código de José. Se reemplazó por hechos verificables: OR-Tools, sin cálculo del LLM y cero sobrecupo.
- **Fuga de privacidad en logs:** la librería `httpx` registraba la URL de Nominatim con la dirección escrita. Se agregó un filtro que oculta esas líneas, y los errores solo registran el tipo de error.
- **Red neuronal demasiado segura fuera de tema:** clasificaba "la tienda de la esquina" como "excluir" con 100% de confianza. Se agregó un filtro de vocabulario conocido y se subió el umbral a 0.6; ahora pide aclaración.
- **"TPL-IND-01" escrito solo no se entendía:** se agregó una regla para códigos de plantilla.
- **Sin padrón, el agente decía "listo" con 0 pasajeros:** se agregó el paso PADRÓN al cuestionario.
- **Pluralización** ("1 registro(s)"): se corrigió la redacción.
- **Formateo de archivos ajenos:** un comando habría reformateado archivos de José; la herramienta lo bloqueó y se formatearon solo los archivos del módulo.
- **Complejidad del código:** al pasar el límite de Ruff y ESLint (≤ 9) se refactorizó en funciones más pequeñas.

## 6. Verificación y evidencias

- **Backend:** 127 pruebas con `pytest` (todas sin red, con repositorio en memoria) y `ruff check` limpio.
- **Frontend:** `npm run build` (ESLint + Vite) y Prettier limpios en los archivos del módulo.
- **Contratos:** las respuestas reales del backend (demo y 7 turnos de chat) se validaron con los esquemas zod del frontend.
- **Prueba manual:** la app corrió en el navegador. Se ejecutó el Caso Traxión y la conversación completa: usar colonia, excluir, optimizar, "¿por qué esas rutas?" y "Costos y KPIs".
- **Control de versiones:** 16 commits pequeños con mensajes `feat:`, `fix:` y `test:`, y PR #1 sin conflictos con `master`.

## 7. Privacidad y uso responsable

- El LLM no recibe datos personales. Todas las respuestas del chat informan `llm_used: false` y `pii_sent_to_llm: false`.
- La dirección que escribe el planeador **sí se envía a Nominatim** (servicio externo de OpenStreetMap), como pide AG-03. **No se guarda:** solo se almacenan las coordenadas, y la dirección no aparece en los logs ni en la conversación.
- Las cifras de costo, CO2 y KPIs salen del motor de José y siempre se dice contra qué línea base se comparan.
- **Un hallazgo que no ocultamos:** en el Caso Chalco, la intensidad de carbono sube de 18.7 a 42.4 gCO2e por pasajero-km frente al benchmark corporativo, probablemente por la distancia del viaje (unos 54 km). Lo marcamos para revisión en lugar de presentarlo como mejora.

## 8. Limitaciones conocidas

- La prioridad que se elige en el chat se registra, pero el motor todavía no la usa.
- El agente no usa el LLM para redactar: el adaptador LLM del proyecto no tiene un método público para eso.
- Las sesiones de conversación viven en memoria y se pierden si se reinicia el servidor.
- El catálogo de colonias solo cubre la zona de Chalco.
- El tiempo a bordo del caso (115–220 min contra un límite de 60) depende de los parámetros de velocidad del motor y de si el servicio de mapas OSRM responde. Está pendiente de validar con el equipo.
