# Eje 1: Planeación de Rutas — Enfoque en Movilidad de Personas (LIPU by TRAXION)

**Producto:** *TraxCopilot*

**Reto del Hackathon:** Diseñar una solución (con IA si ayuda) que ayude a estructurar rutas considerando reglas y restricciones básicas, resolviendo el problema del **diseño de rutas operativas sin criterios estandarizados**.

---

## 1. ¿Qué problema exacto estamos resolviendo? (Explicado de forma clara)

Hoy, en el negocio de transporte de personal y escolar (**LIPU by TRAXION**), **no existe una única forma estandarizada de diseñar una ruta**.

Imagina lo que pasa en la operación diaria con más de $400$ clientes y $8,516$ unidades en cinco regiones del país:

* Un planeador en **Puebla** diseña una ruta para una planta automotriz usando su experiencia y Excel: pone paradas cada $1.2\text{ km}$, manda un autobús de $45$ lugares aunque solo suban $22$ personas y calcula el tiempo de llegada "a ojo".
* Otro planeador en **Monterrey** usa *Tour Solver* con criterios distintos (paradas cada $500\text{ m}$), mientras que el sistema de optimización con IA (*FICO*) propone reasignaciones que el equipo en campo **rechaza en el $67.1\%$ de los casos** porque no entiende por qué el algoritmo movió una unidad o porque el algoritmo no sabía de una restricción local (por ejemplo, una calle muy estrecha o un acuerdo específico con el cliente).

### En resumen, buscamos resolver 4 dolores concretos:
1. **Falta de criterios unificados ("cada quien diseña diferente"):** Las reglas básicas —cuánto debe caminar un pasajero, cuál es la ocupación mínima rentable de un autobús, qué margen de llegada debe haber antes del turno o qué zonas evitar— dependen del criterio individual de cada planeador o región.
2. **Desconexión entre la IA y la operación real (baja adopción):** Según el *Informe Integrado 2025*, TRAXION ya ahorró más de $1.9$ millones de km con su sistema de optimización, pero **solo se implementó el $32.9\%$ de las rutas sugeridas**. El problema no es solo calcular rutas, sino hacer que los planeadores confíen en ellas y puedan incorporar reglas locales sin romper el estándar.
3. **Desperdicio de dinero y kilómetros en vacío:** Al no estandarizar qué unidad sale de qué patio ni consolidar bien la demanda, se recorren kilómetros innecesarios sin pasajeros (*deadhead*) y se subutilizan autobuses. En 2025, el costo por kilómetro en Movilidad de Personas subió **$12.7\%$** (a MXN $16.7/\text{km}$) y el gasto de mantenimiento creció **$19.8\%$**.
4. **Riesgo en seguridad vial y puntualidad:** Si las reglas de descanso de los operadores (**NOM-087-SCT-2-2017**) y de seguridad vial (**ISO 39001**) no se validan *desde el diseño de la ruta*, se generan jornadas con fatiga, retrasos en planta y menor satisfacción del cliente (el NPS cerró en $55\%$ frente a la meta de $66\%$).

---

## 2. ¿Por qué enfocarnos en Movilidad de Personas (LIPU)?

Dentro de los tres segmentos de TRAXION, **Movilidad de Personas** es el caso ideal para ganar el hackathon por tres razones respaldadas en el *Informe Integrado 2025*:

* **Es el motor de rentabilidad del grupo:** Genera el **$54.0\%$ del EBITDA total** (MXN $2,888$ millones, con un margen de $26.2\%$) y transporta a más de **$1.5$ millones de personas al día** en $475.3$ millones de kilómetros anuales.
* **Tiene reglas claras y demostrables en vivo:** A diferencia de la carga pesada (que involucra aduanas y múltiples tipos de remolques), en transporte de personal las reglas (radio de caminata, capacidad de asientos, hora de entrada a turno y descanso del chofer) se entienden en segundos en un mapa interactivo.
* **Conecta negocio + impacto social:** Permite extender exactamente la misma tecnología a los programas de **Fundación TRAXIÓN** (*Transporte con Causa* y *En Ruta por la Educación*).

---

## 3. Nuestra Solución: *TraxCopilot*

Construiremos **TraxCopilot**, un **Estandarizador Inteligente de Rutas**: una herramienta que obliga a que toda ruta de transporte de personal o escolar nazca bajo las mismas reglas corporativas, combinando un **motor matemático exacto** (que nunca inventa distancias) con un **Copiloto de IA explicable** (que traduce reglas de negocio y explica cada decisión al planeador).

### ¿Cómo funciona paso a paso? (Lo que verá el jurado en la demo)

1. **Carga de demanda (Entrada):** El planeador sube un Excel/CSV con los puntos de origen de empleados o alumnos (anonimizados por privacidad), su turno y la planta/escuela de destino.
2. **Selección de plantilla estándar:** Elige un perfil oficial (*Planta Industrial*, *Corporativo*, *Escolar* o *Transporte con Causa*). El sistema carga automáticamente las reglas obligatorias y los objetivos de eficiencia.
3. **Auditoría de la ruta actual (*Antes*):** Si el cliente ya tiene rutas hechas "a mano", el sistema las califica del $0$ al $100$ (**Score de Estandarización**) y marca en rojo qué está mal (ej. *"Ruta 3 tiene $42\%$ de ocupación y 4 paradas a más de $1\text{ km}$ de caminata"*).
4. **Reglas locales con Copiloto de IA:** El planeador escribe en lenguaje natural una necesidad específica del cliente (ej. *"En el turno nocturno no poner paradas en la avenida norte y llegar 20 minutos antes"*). La IA convierte esa frase en una regla estructurada (JSON) y avisa si choca con alguna norma obligatoria (como la NOM-087).
5. **Optimización matemática (*Después*):** Un motor determinista agrupa paradas seguras, asigna la unidad correcta (van de $15\text{--}20$ lugares o autobús de $40\text{--}45$) desde el patio más cercano y calcula el trayecto óptimo.
6. **Explicación y aprobación humana (*Human-in-the-Loop*):** La IA explica en español claro por qué la nueva ruta es mejor (*"Se consolidaron 5 rutas en 4: sube ocupación de $64\%$ a $88\%$ y ahorra $46\text{ km/día}$"*). El planeador aprueba o rechaza indicando el motivo, atacando directamente la baja adopción del $32.9\%$.
7. **Exportación lista para operar:** Descarga el plan de paradas, horarios y geocercas listo para conectarse a *ETA App*, *Schools App* y *Bustracker*.

---

## 4. Catálogo de Reglas y Restricciones que Estandariza la Solución

| Dimensión | Reglas y restricciones en el prototipo | Qué problema resuelve |
| :--- | :--- | :--- |
| **Pasajeros y paradas** | Radio máximo de caminata ($\le 600\text{ m}$), tiempo máximo a bordo ($\le 60\text{ min}$) y llegada obligatoria $15\text{ min}$ antes del turno. | Mejora puntualidad y experiencia del usuario (cierra brecha de NPS de $55\%$ a $66\%$). |
| **Capacidad y flota** | Selección automática de unidad (van vs. autobús), $0\%$ sobrecupo y ocupación objetivo $\ge 85\%$. | Elimina autobuses medio vacíos y frena el alza de $19.8\%$ en mantenimiento. |
| **Patios y kilómetros en vacío** | Asignación obligatoria desde la base/patio más cercano al primer punto de abordaje. | Reduce kilómetros improductivos y el costo de MXN $16.7/\text{km}$. |
| **Seguridad vial y fatiga** | Cumplimiento bloqueante de tiempos de manejo y descanso (**NOM-087-SCT-2-2017**), jornadas LFT y exclusión de zonas de riesgo (**ISO 39001**). | Previene accidentes por fatiga desde la planeación, no solo de forma reactiva. |
| **Sostenibilidad (Planeta)** | Cálculo automático de $\text{gCO}_2\text{e}/\text{pasajero-km}$ (referencia $18.72$) y etiqueta de *"Candidata a Unidad Eléctrica"* en rutas urbanas $<120\text{ km/día}$. | Integra la descarbonización en la decisión diaria y apoya soluciones sostenibles para clientes. |

---

## 5. Arquitectura del MVP (Nivel TRL 5)

Para demostrar un producto funcional en el hackathon (y no solo diapositivas), se propone una arquitectura modular alineada al modelo **Tecnología como Servicio (TaaS)** de TRAXION:

* **Datos de prueba realistas:** $150\text{--}300$ empleados simulados en un corredor industrial real (ej. Puebla, Toluca o Bajío), $1$ planta con $2\text{--}3$ turnos y $2$ patios de salida.
* **Motor geoespacial y de ruteo (Backend en Python / FastAPI):**
  * Agrupación de paradas (*clustering*) respetando radio de caminata (`scikit-learn` / PostGIS).
  * Optimización de rutas con capacidad y ventanas de tiempo (**Google OR-Tools** o **Google Route Optimization API**) sobre distancias reales de calle (OSRM / Google Routes).
* **Copiloto de IA (LLM con salidas estructuradas):**
  * `/parse-rules`: traduce texto del planeador a JSON de reglas validadas (con $0\%$ alucinación matemática, ya que el LLM nunca calcula distancias).
  * `/explain-route`: redacta la explicación de cambios y alertas NOM-087.
* **Interfaz visual (Frontend en React + Leaflet/Mapbox):**
  * Mapa comparativo *"Antes (sin estándar) vs. Después (estandarizado)"*.
  * Panel de reglas activas, chat del copiloto y 4 tarjetas KPI en vivo: `Score de Estandarización`, `Ocupación (%)`, `Ahorro mensual (MXN)` y `kgCO2e evitados`.

---

## 6. Diferenciador Ganador para el Jurado (Fundación TRAXIÓN + Bécalos)

1. **Impacto financiero directo sin comprar más camiones:** Proyectar que llevar la adopción de rutas optimizadas del **$32.9\%$ actual al $70\%$** duplica el impacto en ahorro de kilómetros y combustible usando la flota existente.
2. **Modo "Movilidad con Causa" (1 clic):** Incluir una plantilla social en el mismo prototipo para optimizar los **$720$ servicios anuales de Transporte con Causa** ($369,623$ beneficiarios en 2025) y la ubicación de las aulas móviles de **En Ruta por la Educación** ($189$ localidades), demostrando cómo el estándar genera valor tanto económico como social.