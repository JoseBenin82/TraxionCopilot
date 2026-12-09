# Flujo End-to-End del Servicio — TraxCopilot (MVP TRL 5)

**Proyecto:** *TraxCopilot* (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION)  
**Nivel de Madurez Objetivo:** MVP — TRL 5 (*Tecnología validada en entorno relevante*)  
**Propósito:** Documentar el recorrido completo de extremo a extremo (*end-to-end*) del servicio, desde la carga de demanda hasta la publicación de rutas aprobadas en el ecosistema TaaS de TRAXION, detallando actores, decisiones, arquitectura desacoplada y puntos de control normativo.

---

## 1. Vista General del Flujo End-to-End

El flujo de **TraxCopilot** combina un **motor matemático determinista** ($0\%$ alucinación en distancias, tiempos y capacidades) con un **Copiloto de IA explicable** (traducción de reglas y justificación de cambios bajo esquema *Human-in-the-Loop*).

```mermaid
flowchart TD
    A["1. Ingesta y Anonimización<br/>(CU-01 | CSV/Excel -> PII Drop)"] --> B["2. Plantilla de Estándares<br/>(CU-02 | Reglas Duras y Blandas)"]
    B --> C{"¿Existen rutas<br/>actuales As-Is?"}
    C -- Sí --> D["3. Auditoría As-Is<br/>(CU-03 | Score 0-100 y fallas)"]
    C -- No --> E["4. Reglas Locales con IA<br/>(CU-04 | /parse-rules + Pydantic)"]
    D --> E
    E --> F["5. Motor Determinista VRP<br/>(CU-05 | Clustering + OR-Tools + NOM-087)"]
    F --> G{"¿Solución factible<br/>y 100% NOM-087?"}
    G -- No --> E
    G -- Sí --> H["6. Explicación IA y Aprobación<br/>(CU-06 | /explain-route + Human-in-the-Loop)"]
    H --> I{"Decisión del<br/>Planeador"}
    I -- Ajustar en mapa --> F
    I -- Rechazar + Motivo --> J["Bitácora de Adopción<br/>(Cierre brecha 32.9% -> >=70%)"]
    I -- Aprobar --> K["7. Tablero Financiero y ASG<br/>(CU-07 | Antes vs. Después)"]
    K --> L["8. Exportación TaaS<br/>(CU-08 | CSV / GeoJSON / API REST)"]
    L --> M["Ecosistema TRAXION<br/>(ETA App, Schools App, Bustracker)"]
```

---

## 2. Etapas Detalladas del Flujo Operativo

### Etapa 1: Ingesta y Anonimización de Demanda (`CU-01` — Sprint 1)
* **Actor:** Planeador de Rutas.
* **Entrada:** Archivo CSV/Excel con padrón de empleados o alumnos (`id`, coordenadas o dirección, turno, sede destino), ubicación de planta/escuela y catálogo de patios base disponibles.
* **Procesamiento:**
  1. Validación de estructura, tipos de datos y polígono geográfico.
  2. **Filtro de Privacidad (ARCO / ISO 27001):** Eliminación automática de datos personales identificables (PII: nombres, teléfonos, correos, CURP), asignación de un `token_pasajero` interno y proyección del domicilio al nodo vial más cercano.
  3. Persistencia en base geoespacial y renderizado del mapa de calor por turno.
* **Salida:** Dataset limpio, anonimizado y georreferenciado.
* **Excepción:** Filas con coordenadas inválidas se aíslan en un reporte descargable sin bloquear el procesamiento de los registros válidos.

### Etapa 2: Selección de Plantilla de Estándares (`CU-02` — Sprint 1)
* **Actor:** Planeador de Rutas (selección) / Administrador TaaS (catálogo maestro).
* **Entrada:** Perfil de servicio (*Planta Industrial 3 turnos*, *Corporativo*, *Escolar* o *Transporte con Causa*).
* **Procesamiento:**
  1. Carga de **Reglas Duras (bloqueadas):** Capacidad máxima de unidad ($0\%$ sobrecupo), cumplimiento NOM-087-SCT-2-2017 y LFT, zonas viales restringidas (ISO 39001 / SIGI).
  2. Carga de **Reglas Blandas (parametrizables dentro de rangos):** Radio máximo de caminata ($\le 600\text{ m}$), tiempo máximo a bordo ($\le 60\text{ min}$), ocupación objetivo ($\ge 85\%$), holgura de llegada ($\ge 15\text{ min}$ antes del turno).
  3. Registro de versión de la plantilla en la bitácora del escenario.
* **Excepción:** Flexibilizar una regla blanda fuera del umbral corporativo (ej. ocupación de $55\%$) marca el parámetro en ámbar y exige autorización del Supervisor de Operaciones.

### Etapa 3: Auditoría de Rutas Actuales *As-Is* (`CU-03` — Sprint 1) *(Opcional)*
* **Actor:** Planeador de Rutas + Motor Cartográfico (OSRM / Google Routes).
* **Entrada:** Archivo de rutas diseñadas manualmente (paradas, secuencia, tipo de unidad y horarios).
* **Procesamiento:**
  1. Cálculo de distancias reales, tiempos con matriz de tráfico por turno, ocupación efectiva y distancias peatonales pasajero-parada.
  2. Evaluación contra la plantilla activa para generar el **Score de Estandarización ($0\text{--}100$)**.
  3. Resaltado en rojo en el mapa de desviaciones exactas (paradas $> 600\text{ m}$, subutilización $< 65\%$, riesgo de llegada tardía o infracción NOM-087).
* **Salida:** Línea base *As-Is* cuantificada en score, km, costo estimado y emisiones. *(Si es un cliente nuevo sin rutas previas, se omite esta etapa).*

### Etapa 4: Traducción de Reglas Locales con Copiloto IA (`CU-04` — Sprint 2)
* **Actor:** Planeador de Rutas + API LLM (*Structured Outputs*, cero retención/reentrenamiento).
* **Entrada:** Instrucción en lenguaje natural del planeador (ej. *"En turno nocturno no poner paradas en el tramo norte por falta de alumbrado y llegar 20 minutos antes"*).
* **Procesamiento:**
  1. Verificación previa de ausencia de PII en el texto.
  2. Envío al endpoint `/parse-rules` del LLM, que retorna un JSON estructurado con la regla propuesta y nivel de confianza.
  3. **Validador Determinista (Pydantic / JSON Schema):** Verifica sintaxis y comprueba que la nueva regla no contradiga ninguna Regla Dura (NOM-087, capacidad o seguridad vial).
  4. Presentación de tarjeta legible al planeador para confirmación en un clic.
* **Excepciones:**
  * *Conflicto normativo:* Bloquea la regla, explica el conflicto y sugiere un ajuste válido.
  * *Ambigüedad:* El copiloto formula una pregunta puntual de aclaración antes de generar el JSON.

### Etapa 5: Optimización Determinista y Validación NOM-087 (`CU-05` — Sprint 1)
* **Actor:** Planeador de Rutas + Backend Python/FastAPI + Motor Cartográfico.
* **Entrada:** Demanda anonimizada, plantilla y reglas confirmadas, flota disponible por patio (vans $15\text{--}20$ pax, autobuses $40\text{--}45$ pax).
* **Procesamiento (SLA $< 15\text{ s}$ para $300$ pasajeros):**
  1. **Fase 1 — Clustering Geoespacial:** Agrupa pasajeros en paradas seguras dentro del radio de caminata y fuera de polígonos restringidos (`scikit-learn` / PostGIS).
  2. **Fase 2 — Optimización CVRPTW:** Solver matemático (**Google OR-Tools** / **Google Route Optimization**) asigna el tipo óptimo de unidad desde el patio más cercano, minimizando kilómetros totales y en vacío (*deadhead*), asegurando ocupación $\ge 85\%$ y ventana de llegada.
  3. **Fase 3 — Validador Bloqueante NOM-087 / LFT:** Verifica tiempos máximos de conducción continua y descansos obligatorios en encadenamiento de turnos ($100\%$ cumplimiento).
  4. **Fase 4 — Cálculo de Métricas y Etiquetado EV:** Calcula Score de Estandarización, diésel ($4.10\text{ km/l}$ o $0.244\text{ l/km}$), costo operativo (referencia MXN $16.7/\text{km}$), intensidad de carbono ($\text{gCO}_2\text{e}/\text{pasajero-km}$, referencia $18.72$) y etiqueta como **Candidata EV** toda ruta urbana $< 120\text{ km/día}$ con retorno a base.
* **Excepciones:** Si hay infactibilidad matemática, identifica la restricción causante y sugiere relajar una regla blanda o sumar una unidad. Si hay infracción NOM-087, divide el bloque o exige relevo de operador.

### Etapa 6: Explicabilidad y Aprobación *Human-in-the-Loop* (`CU-06` — Sprint 2)
* **Actor:** Planeador de Rutas / Supervisor de Operaciones + API LLM.
* **Entrada:** Resumen estructurado de métricas y cambios (sin PII).
* **Procesamiento:**
  1. El endpoint `/explain-route` genera una justificación clara por ruta en español (ej. *"Se fusionaron R2 y R5 con un autobús desde Patio Norte: sube ocupación de $61\%$ a $89\%$, ahorra $38\text{ km/día}$ y mantiene trayecto máximo en $44\text{ min}$"*).
  2. El planeador revisa el mapa interactivo (*Antes vs. Después*) y ejecuta una acción:
     * **Aprobar:** Cambia estado a `APROBADA` y registra usuario, timestamp y versión de reglas en bitácora.
     * **Ajustar manualmente:** Mover una parada en el mapa re-ejecuta el validador de reglas en tiempo real.
     * **Rechazar:** Exige seleccionar un motivo estructurado (*obra vial temporal*, *calle estrecha*, *acuerdo comercial*, *inseguridad en parada*) para retroalimentar el aprendizaje operativo y elevar la adopción del $32.9\%$ histórico a $\ge 70\%$.

### Etapa 7: Evaluación de Impacto Financiero, Operativo y ASG (`CU-07` — Sprint 2)
* **Actor:** Planeador de Rutas, Equipo Comercial y Sostenibilidad (CSO).
* **Procesamiento:** Consolida la comparativa *Antes vs. Después* (o contra benchmark corporativo) en 4 tarjetas alineadas al Balanced Scorecard de TRAXION:
  * **Operación:** Score de estandarización ($\ge 90/100$), unidades requeridas, ocupación promedio y puntualidad teórica (OTIF $\ge 98\%$).
  * **Finanzas:** Km totales/vacío evitados ($-8\%$ a $-15\%$), ahorro marginal en combustible y ahorro total cuando se reducen unidades activas.
  * **Personas:** $100\%$ cumplimiento NOM-087 y $\ge 95\%$ de pasajeros dentro del radio de caminata.
  * **Planeta:** $\text{tCO}_2\text{e}$ evitadas (GHG Protocol), reducción de $\text{gCO}_2\text{e}/\text{pasajero-km}$ ($-8\%$ a $-12\%$) y rutas candidatas a flota eléctrica.
* **Salida:** Reporte ejecutivo auditable para licitaciones comerciales y reportes ASG.

### Etapa 8: Exportación y Publicación vía TaaS (`CU-08` — Sprint 3)
* **Actor:** Supervisor de Operaciones + Sistemas Externos (*ETA App*, *Schools App*, *Bustracker*).
* **Precondición Bloqueante:** Escenario en estado `APROBADO` y $0$ alertas NOM-087.
* **Salida:** Empaquetado estándar disponible por descarga directa y API REST documentada (OpenAPI/Swagger):
  1. Manifiesto de Paradas y Horarios (`CSV` / `JSON`).
  2. Trazos y Geocercas de Parada (`GeoJSON`).
  3. Resumen de Asignación de Flota por patio.

---

## 3. Flujo Alterno Especial: Modo "Movilidad con Causa" (`CU-09` — Sprint 3)

Para extender el impacto hacia **Fundación TRAXIÓN** (*Transporte con Causa* y *En Ruta por la Educación*), el flujo reutiliza exactamente la misma arquitectura cambiando únicamente la plantilla en la **Etapa 2**:

1. El coordinador activa la plantilla **Movilidad con Causa** e ingresa comunidades beneficiarias y presupuesto máximo de unidades o kilómetros donados.
2. En la **Etapa 5**, el solver sustituye la función objetivo (*minimizar costo/km*) por **"maximizar beneficiarios atendidos dentro de la restricción presupuestal y de seguridad vial"**.
3. En la **Etapa 7**, el tablero reporta **personas beneficiadas por kilómetro donado** y emisiones controladas.

---

## 4. Arquitectura de Flujo de Datos y Desacoplamiento (IA vs. Solver)

| Capa | Componente | Qué Recibe | Qué Produce | Garantía de Gobernanza |
| :--- | :--- | :--- | :--- | :--- |
| **Presentación** | Frontend React + Leaflet/Mapbox | Acciones del planeador, CSV de demanda, ajustes en mapa. | Mapa *Antes vs. Después*, chat copiloto, 4 tarjetas KPI. | Control de acceso por rol (RBAC) y bitácora de decisiones. |
| **Privacidad** | Módulo Anonimizador | Padrón crudo con direcciones/IDs. | `token_pasajero` + coordenadas proyectadas a nodo vial. | $100\%$ cumplimiento ARCO; cero PII hacia APIs externas. |
| **IA Explicable** | LLM (`/parse-rules` y `/explain-route`) | Reglas en texto natural; resumen numérico de rutas. | JSON de reglas (validado con Pydantic); texto explicativo. | $0\%$ alucinación matemática; cero retención/reentrenamiento. |
| **Optimización** | Backend Python/FastAPI + OR-Tools + OSRM | Demanda anonimizada + JSON de reglas + matriz de tráfico. | Paradas, asignación de flota, horarios, validación NOM-087. | $100\%$ determinista; tiempo de cómputo $< 15\text{ s}$ ($300$ pax). |
| **Interoperabilidad** | API REST TaaS (OpenAPI/Swagger) | Escenario en estado `APROBADO`. | Manifiestos `CSV/JSON` y geocercas `GeoJSON`. | Integración directa con *ETA App*, *Schools App* y *Bustracker*. |

---

## 5. Puntos de Control Críticos (*Quality Gates* del Servicio)

1. **Gate 1 — Privacidad en Ingesta (`CU-01`):** Ningún dato personal identificable se persiste ni se envía a modelos de IA.
2. **Gate 2 — Integridad Normativa (`CU-04`):** Ninguna regla en lenguaje natural puede sobrescribir una Regla Dura (NOM-087, capacidad máxima o zona restringida ISO 39001).
3. **Gate 3 — Factibilidad y Seguridad Vial (`CU-05`):** El motor bloquea cualquier solución con infracción de conducción/descanso NOM-087 o sobrecupo.
4. **Gate 4 — Supervisión Humana (`CU-06`):** Ninguna ruta pasa a producción sin aprobación explícita del planeador/supervisor (Política de IA Responsable).
5. **Gate 5 — Bloqueo de Exportación (`CU-08`):** La API TaaS rechaza la exportación de cualquier escenario no aprobado o con alertas activas.