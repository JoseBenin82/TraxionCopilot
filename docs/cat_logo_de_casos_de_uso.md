# Catálogo de Casos de Uso — TraxCopilot

**Proyecto:** *TraxCopilot* (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION)  
**Nivel de Madurez Objetivo:** MVP — TRL 5 (*Tecnología validada en entorno relevante*)  
**Base Documental:** Informe Integrado 2025 de Grupo TRAXION y Análisis de Requerimientos (SRS)

---

## 1. Catálogo de Actores y Mapa General de Casos de Uso

### 1.1. Actores del Sistema
* **Planeador de Rutas (Actor Primario):** Diseña, audita, ajusta y aprueba rutas diarias o por licitación de clientes.
* **Supervisor de Operaciones / Torre de Control (Actor Primario):** Autoriza excepciones controladas, monitorea la tasa de adopción y libera manifiestos a despacho.
* **Equipo Comercial / Sostenibilidad (Actor Secundario):** Consulta ahorros proyectados, emisiones evitadas y rutas candidatas a electrificación.
* **Administrador TaaS / Gobernanza (Actor Secundario):** Administra plantillas corporativas maestras, roles de acceso (RBAC) y bitácoras de auditoría de IA.
* **Sistemas Externos (Actores de Sistema):** Motor cartográfico y de tráfico (OSRM / Google Routes), API de LLM (únicamente *Structured Outputs* y redacción explicable) y ecosistema operativo TRAXION (*ETA App*, *Schools App*, *Bustracker*, *SIGI*).

### 1.2. Matriz Resumen de Casos de Uso

| ID | Caso de Uso | Actor Principal | Requerimientos Asociados | Prioridad MVP |
| :--- | :--- | :--- | :--- | :--- |
| **CU-01** | Cargar y anonimizar padrón de demanda | Planeador de Rutas | RF-01, RNF-04 | Must |
| **CU-02** | Seleccionar y gestionar plantilla de estándares | Planeador / Admin TaaS | RF-02 | Must |
| **CU-03** | Auditar rutas operativas actuales (*As-Is*) | Planeador de Rutas | RF-03, RNF-06 | Must |
| **CU-04** | Traducir reglas operativas en lenguaje natural (Copiloto IA) | Planeador de Rutas | RF-07, RNF-01, RNF-02 | Must |
| **CU-05** | Generar y optimizar rutas con validación NOM-087 | Planeador de Rutas | RF-04, RF-05, RF-06, RNF-01, RNF-03 | Must |
| **CU-06** | Revisar explicación de IA y aprobar/rechazar rutas (*Human-in-the-Loop*) | Planeador / Supervisor | RF-08, RNF-02 | Must |
| **CU-07** | Evaluar impacto financiero, operativo y ASG (*Antes vs. Después*) | Planeador / Comercial / CSO | RF-09 | Must |
| **CU-08** | Exportar manifiestos y geocercas vía TaaS | Supervisor / Sistemas Externos | RF-10, RNF-05 | Should |
| **CU-09** | Planear ruta social ("Movilidad con Causa") | Planeador / Fundación TRAXIÓN | RF-11 | Could |

---

## 2. Especificación Detallada de Casos de Uso

### CU-01: Cargar y anonimizar padrón de demanda
* **Actores:** Planeador de Rutas (primario).
* **Precondiciones:** El usuario está autenticado bajo su rol (RBAC) y cuenta con un archivo CSV/Excel de pasajeros con columnas mínimas (`id_empleado/alumno`, `lat`, `lon` o dirección, `turno`, `sede_destino`).
* **Flujo Principal:**
  1. El planeador selecciona "Nuevo Escenario" en **TraxCopilot** y carga el archivo de demanda junto con la ubicación de la planta/escuela y los patios base disponibles.
  2. El sistema valida estructura, tipos de datos y rangos geográficos de las coordenadas.
  3. El módulo de privacidad aplica seudonimización: elimina nombres y datos personales identificables (PII), asigna un `token_pasajero` interno y proyecta el domicilio al nodo vial más cercano conforme a la Política de Protección de Datos y derechos ARCO.
  4. El sistema almacena el lote en la base geoespacial y despliega el mapa de calor de demanda por turno.
* **Flujos Alternos / Excepciones:**
  * *E1 (Registros inválidos o fuera de polígono):* El sistema aísla las filas con error, genera un reporte descargable con el motivo por fila y permite continuar únicamente con los registros válidos o corregir y recargar.
  * *E2 (Archivo con PII sensible no declarada):* El validador detecta columnas adicionales de texto personal (teléfono, correo, CURP) y las descarta automáticamente antes de persistir el dataset.
* **Postcondiciones:** Demanda limpia, anonimizada y georreferenciada lista para auditoría o generación de rutas.

---

### CU-02: Seleccionar y gestionar plantilla de estándares
* **Actores:** Planeador de Rutas (selección), Administrador TaaS (gestión de catálogo maestro).
* **Precondiciones:** Existe un escenario creado (CU-01) y al menos una plantilla corporativa activa.
* **Flujo Principal:**
  1. El planeador elige el perfil oficial de servicio: *Planta Industrial (3 turnos)*, *Corporativo*, *Escolar* o *Transporte con Causa*.
  2. El sistema precarga automáticamente dos bloques:
     * **Reglas Duras** (bloqueadas para edición libre): capacidad máxima de unidad, cumplimiento NOM-087-SCT-2-2017 y LFT, polígonos viales restringidos ISO 39001/SIGI.
     * **Reglas Blandas** (editables dentro de márgenes corporativos): radio máximo de caminata, tiempo máximo a bordo, ocupación objetivo $\ge 85\%$, holgura de llegada.
  3. El sistema fija la versión de la plantilla en la bitácora del escenario.
* **Flujos Alternos / Excepciones:**
  * *A1 (Solicitud de excepción por contrato):* Si el planeador intenta flexibilizar un umbral fuera del rango permitido (ej. aceptar ocupación de $55\%$), el sistema marca el parámetro en ámbar y exige autorización del Supervisor de Operaciones.
* **Postcondiciones:** Reglas estandarizadas vinculadas al escenario con control de versión.

---

### CU-03: Auditar rutas operativas actuales (*As-Is*)
* **Actores:** Planeador de Rutas (primario), Motor Cartográfico/Tráfico (externo).
* **Precondiciones:** Escenario con demanda (CU-01) y plantilla activa (CU-02); el planeador posee un archivo con las rutas actuales diseñadas manualmente.
* **Flujo Principal:**
  1. El planeador carga el archivo de rutas actuales (paradas, secuencia, tipo de unidad asignada y horarios).
  2. El sistema calcula distancias reales, tiempos con matriz de tráfico por turno, ocupación por unidad y distancias peatonales pasajero-parada.
  3. El motor de reglas contrasta cada ruta contra la plantilla activa y calcula el **Score de Estandarización ($0\text{--}100$)**.
  4. El sistema despliega el mapa actual resaltando en rojo las desviaciones exactas (ej. paradas fuera del radio de $600\text{ m}$, sobrecupo, subutilización $<65\%$, riesgo de llegada tardía o violación de tiempos de descanso NOM-087).
* **Flujos Alternos / Excepciones:**
  * *A1 (Cliente nuevo sin rutas previas):* El planeador omite este caso de uso y pasa directo a CU-04 o CU-05.
* **Postcondiciones:** Línea base *As-Is* cuantificada en score, km, costo estimado y emisiones para comparativa posterior.

---

### CU-04: Traducir reglas operativas en lenguaje natural (Copiloto IA)
* **Actores:** Planeador de Rutas (primario), API de LLM (externo).
* **Precondiciones:** Escenario con plantilla activa (CU-02).
* **Flujo Principal:**
  1. El planeador escribe una restricción particular del cliente o del corredor en lenguaje natural (ej. *"En turno nocturno no poner paradas en el tramo norte por falta de alumbrado y llegar 20 minutos antes de entrada"*).
  2. El sistema verifica que el texto no contenga datos personales y lo envía al endpoint `/parse-rules` del LLM configurado con *Structured Outputs* y política de cero retención/reentrenamiento.
  3. El LLM devuelve un objeto JSON estructurado con la(s) restricción(es) propuesta(s) y el nivel de confianza.
  4. El validador determinista (JSON Schema / Pydantic) verifica la sintaxis y comprueba que la nueva regla no contradiga una Regla Dura corporativa (NOM-087, capacidad o seguridad vial).
  5. El sistema muestra al planeador una tarjeta legible con la regla traducida para que la confirme con un clic.
* **Flujos Alternos / Excepciones:**
  * *E1 (Conflicto con Regla Dura):* Si la instrucción intenta vulnerar la NOM-087 o sobrecargar una unidad, el sistema bloquea la regla, explica el conflicto normativo y sugiere un ajuste válido.
  * *E2 (Instrucción ambigua):* Si el nivel de confianza es bajo o faltan parámetros (ej. no indica a qué turno aplica), el copiloto formula una pregunta puntual de aclaración antes de generar el JSON.
* **Postcondiciones:** Regla personalizada validada, libre de conflictos e incorporada a la configuración del solver.

---

### CU-05: Generar y optimizar rutas con validación NOM-087
* **Actores:** Planeador de Rutas (primario), Motor Cartográfico/Tráfico (externo).
* **Precondiciones:** Demanda cargada (CU-01), plantilla y reglas confirmadas (CU-02/CU-04), y catálogo de flota disponible por patio (vans $15\text{--}20$ pax, autobuses $40\text{--}45$ pax).
* **Flujo Principal:**
  1. El planeador ejecuta "Generar Rutas Estandarizadas".
  2. **Fase 1 (Clustering geoespacial):** El motor determinista agrupa pasajeros en paradas seguras dentro del radio máximo de caminata y fuera de zonas restringidas.
  3. **Fase 2 (Optimización CVRPTW):** El solver matemático (Google OR-Tools / Google Route Optimization) asigna el tipo óptimo de unidad desde el patio más cercano, minimizando kilómetros totales y en vacío (*deadhead*), asegurando ocupación objetivo y llegada dentro de ventana de turno.
  4. **Fase 3 (Validador bloqueante NOM-087 / LFT):** El sistema verifica que ninguna ruta o encadenamiento de turnos exceda tiempos máximos de conducción continua o viole descansos obligatorios.
  5. **Fase 4 (Cálculo de métricas):** El motor calcula Score de Estandarización, consumo estimado de diésel (referencia $4.10\text{ km/l}$), costo operativo (referencia MXN $16.7/\text{km}$), emisiones ($\text{gCO}_2\text{e}/\text{pasajero-km}$, referencia $18.72$) y marca circuitos urbanos $<120\text{ km/día}$ con retorno a base como **Candidata EV**.
  6. El sistema renderiza las rutas propuestas en el mapa en menos de $15\text{ segundos}$ (para $300$ pasajeros).
* **Flujos Alternos / Excepciones:**
  * *E1 (Infactibilidad matemática):* Si las restricciones combinadas no tienen solución (ej. flota insuficiente en patio cercano o ventana demasiado estrecha), el solver identifica la restricción causante y sugiere relajar una regla blanda específica o agregar una unidad.
  * *E2 (Infracción NOM-087 detectada en encadenamiento):* El sistema impide finalizar la asignación y divide automáticamente el bloque o solicita relevo de operador.
* **Postcondiciones:** Propuesta de rutas matemáticamente factible, $100\%$ determinista ($0\%$ alucinación de IA) y cumplidora de NOM-087.

---

### CU-06: Revisar explicación de IA y aprobar/rechazar rutas (*Human-in-the-Loop*)
* **Actores:** Planeador de Rutas (primario), Supervisor de Operaciones (aprobador de excepciones), API de LLM (externo).
* **Precondiciones:** Existen rutas propuestas por el solver (CU-05).
* **Flujo Principal:**
  1. El sistema envía únicamente el resumen estructurado de métricas y cambios (sin PII) al endpoint `/explain-route` del LLM.
  2. El copiloto presenta una explicación clara por ruta (ej. *"Se fusionaron rutas R2 y R5 con un autobús desde Patio Norte: sube ocupación de $61\%$ a $89\%$, ahorra $38\text{ km/día}$ y mantiene trayecto máximo en $44\text{ min}$"*).
  3. El planeador inspecciona el mapa interactivo (*Antes vs. Después*) y selecciona una acción por ruta: **Aprobar**, **Ajustar manualmente** o **Rechazar**.
  4. Al aprobar, el sistema cambia el estado de la ruta a `APROBADA` y registra usuario, timestamp, versión de reglas y decisión en la bitácora de auditoría.
* **Flujos Alternos / Excepciones:**
  * *A1 (Rechazo de ruta sugerida):* El sistema exige seleccionar un motivo estructurado de catálogo (*obra vial temporal*, *calle estrecha para autobús*, *acuerdo comercial especial*, *inseguridad en punto de parada*) para alimentar el aprendizaje operativo y cerrar la brecha histórica de adopción ($32.9\%$ en FICO).
  * *A2 (Ajuste manual en mapa):* Si el planeador mueve una parada manualmente, el sistema re-ejecuta el validador de reglas (CU-03/CU-05) en tiempo real para advertir si el cambio rompe alguna restricción.
* **Postcondiciones:** Rutas formalmente aprobadas bajo supervisión humana conforme a la Política de IA Responsable y tasa de adopción actualizada.

---

### CU-07: Evaluar impacto financiero, operativo y ASG (*Antes vs. Después*)
* **Actores:** Planeador de Rutas, Equipo Comercial, Equipo de Sostenibilidad (CSO).
* **Precondiciones:** Existe al menos una ruta propuesta o aprobada (CU-05/CU-06) y opcionalmente una línea base *As-Is* (CU-03).
* **Flujo Principal:**
  1. El usuario abre la vista de "Tablero de Impacto".
  2. El sistema presenta la comparativa consolidada en cuatro bloques alineados al Balanced Scorecard de TRAXION:
     * **Operación:** Score de estandarización, unidades requeridas, ocupación promedio y puntualidad estimada (OTIF).
     * **Finanzas:** Km totales/vacío evitados, ahorro marginal de combustible (a $0.244\text{ l/km}$) y ahorro total si se reducen unidades activas (base MXN $16.7/\text{km}$).
     * **Personas:** $100\%$ cumplimiento NOM-087 y $\%$ de pasajeros dentro del radio máximo de caminata.
     * **Planeta:** $\text{tCO}_2\text{e}$ evitadas (metodología GHG Protocol), reducción de $\text{gCO}_2\text{e}/\text{pasajero-km}$ y listado de rutas etiquetadas como candidatas a flota eléctrica.
  3. El usuario exporta el reporte ejecutivo en formato estructurado para licitación comercial o evidencia ASG.
* **Flujos Alternos / Excepciones:**
  * *A1 (Sin línea base manual):* El sistema compara la propuesta optimizada contra el benchmark corporativo estándar del segmento (ej. $18.72\text{ gCO}_2\text{e}/\text{pasajero-km}$ y ocupación meta de $85\%$).
* **Postcondiciones:** Caso de negocio financiero y ambiental cuantificado y auditable por cliente.

---

### CU-08: Exportar manifiestos y geocercas vía TaaS
* **Actores:** Supervisor de Operaciones (primario), Sistemas Externos (*ETA App*, *Schools App*, *Bustracker*).
* **Precondiciones:** Escenario con estado `APROBADO` (CU-06).
* **Flujo Principal:**
  1. El supervisor selecciona "Publicar / Exportar Plan de Rutas".
  2. El sistema empaqueta las rutas aprobadas en tres artefactos estándar: Manifiesto de Paradas y Horarios (CSV/JSON), Trazos y Geocercas de Parada (GeoJSON) y Resumen de Asignación de Flota.
  3. El sistema valida el esquema de salida y lo habilita tanto para descarga directa como mediante endpoint REST autenticado (OpenAPI/Swagger) bajo el modelo horizontal **Tecnología como Servicio (TaaS)**.
* **Flujos Alternos / Excepciones:**
  * *E1 (Intento de exportar escenario no aprobado o con alerta NOM-087):* El sistema bloquea la exportación y redirige al paso de aprobación (CU-06).
* **Postcondiciones:** Paquete operativo listo para consumo inmediato en plataformas de monitoreo y operación diaria.

---

### CU-09: Planear ruta social ("Movilidad con Causa") *(Diferenciador Hackathon)*
* **Actores:** Planeador de Rutas / Coordinador Fundación TRAXIÓN.
* **Precondiciones:** Solicitud de traslado solidario o despliegue de aula móvil (*En Ruta por la Educación* / *Transporte con Causa*).
* **Flujo Principal:**
  1. El usuario activa la plantilla "Movilidad con Causa" (CU-02) e ingresa puntos de recolección/comunidades beneficiarias y presupuesto máximo de unidades o kilómetros donados.
  2. El solver cambia la función objetivo de "minimizar costo/unidad" a **"maximizar beneficiarios atendidos dentro de la restricción presupuestal y de seguridad vial"**.
  3. El sistema genera el itinerario y reporta el impacto social estimado (personas beneficiadas por km donado y emisiones controladas).
* **Postcondiciones:** Ruta social optimizada que extiende el valor del MVP hacia el brazo social de Fundación TRAXIÓN.

---

## 3. Matriz de Trazabilidad (Casos de Uso $\leftrightarrow$ Requerimientos $\leftrightarrow$ KPI TRL 5)

| Caso de Uso | RF / RNF Cubiertos | KPI TRL 5 que Valida |
| :--- | :--- | :--- |
| **CU-01** | RF-01, RNF-04 | $100\%$ trazabilidad y anonimización PII (ARCO / ISO 27001) |
| **CU-02** | RF-02 | Estandarización uniforme entre las 5 regiones y $+400$ clientes |
| **CU-03** | RF-03, RNF-06 | Línea base del Índice de Estandarización (Score $0\text{--}100$) |
| **CU-04** | RF-07, RNF-01, RNF-02 | Precisión de traducción de reglas IA $\ge 95\%$ |
| **CU-05** | RF-04, RF-05, RF-06, RNF-01, RNF-03 | $100\%$ NOM-087; $0\%$ alucinación matemática; tiempo $<15\text{ s}$; ocupación $\ge 85\%$; $-8\%$ a $-15\%$ km vacío |
| **CU-06** | RF-08, RNF-02 | Tasa de adopción $\ge 70\%$ (vs. $32.9\%$ actual) + $100\%$ *human-in-the-loop* |
| **CU-07** | RF-09 | Ahorro operativo ($-5\%$ a $-10\%$); $-8\%$ a $-12\%$ $\text{gCO}_2\text{e}/\text{pasajero-km}$; $100\%$ detección rutas EV |
| **CU-08** | RF-10, RNF-05 | $100\%$ exportación estándar JSON/GeoJSON/CSV vía API TaaS |
| **CU-09** | RF-11 | Cobertura optimizada para los $720$ servicios anuales de Transporte con Causa |