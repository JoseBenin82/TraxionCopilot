# KPIs del Servicio — TraxCopilot (MVP TRL 5)

**Proyecto:** *TraxCopilot* (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION)

**Nivel de Madurez Objetivo:** MVP — TRL 5 (*Tecnología validada en entorno relevante*)

**Base Documental:** Informe Integrado 2025 de Grupo TRAXION (alineado al Balanced Scorecard corporativo: métricas financieras, operativas y ASG).

---

## 1. KPIs de Rentabilidad y Eficiencia Operativa (Core de Negocio)

Estos indicadores atacan el incremento de $12.7\%$ en el costo por kilómetro de Movilidad de Personas y la baja adopción histórica de rutas optimizadas.

| KPI | Fórmula Medible | Línea Base TRAXION (2025) | Meta MVP (TRL 5) | Validación en Entorno Relevante |
| :--- | :--- | :--- | :--- | :--- |
| **Tasa de Adopción de Rutas Sugeridas** | $\frac{\text{Rutas aprobadas por planeador}}{\text{Rutas generadas}} \times 100$ | $32.9\%$ de adopción en el sistema de optimización con IA (FICO). | $\ge 70\%$ en pruebas con escenarios reales y panel de planeadores. | Registro de decisiones (*Aceptada / Ajustada / Rechazada + motivo*) en el módulo *human-in-the-loop*. |
| **Reducción de Kilómetros Improductivos (*Deadhead*)** | $\frac{\text{Km vacío}_{\text{actual}} - \text{Km vacío}_{\text{estándar}}}{\text{Km vacío}_{\text{actual}}} \times 100$ | $475.3$ millones de km recorridos en Personas; FICO evitó $>1.9\text{ M km}$. | $-8\%$ a $-15\%$ en kilómetros totales/en vacío del corredor piloto. | Comparación en mapa real (OSRM / Google Routes) entre diseño manual previo y salida del solver desde patios base. |
| **Factor de Ocupación Promedio por Unidad** | $\frac{\text{Pasajeros asignados}}{\text{Capacidad nominal de unidad}} \times 100$ | Flota de $8,516$ unidades (vans y autobuses); mantenimiento subió $19.8\%$ por preparación de circuitos. | $\ge 85\%$ de ocupación promedio y $0\%$ de rutas debajo de $65\%$ sin justificación. | Auditoría automática del parque asignado (van $15\text{--}20$ pax vs. autobús $40\text{--}45$ pax) frente a la demanda real del turno. |
| **Ahorro Operativo Estimado por Km y Combustible** | $\Delta\text{Km evitados} \times \text{Costo marginal/km}$ (y referencia vs. costo total/km) | Costo total: MXN $16.7/\text{km}$; consumo promedio diésel: $0.244\text{ l/km}$ ($4.10\text{ km/l}$). | $-5\%$ a $-10\%$ en costo directo de combustible/operación del circuito. | Cálculo automático en dashboard multiplicando km evitados por rendimiento diésel ($4.10\text{ km/l}$) y costo/km. |

> **Nota financiera para el pitch:** Separar el **costo total por kilómetro** (MXN $16.7/\text{km}$, que incluye nómina, mantenimiento, combustible, peajes y depreciación) del **ahorro marginal en ruta** (combustible a $0.244\text{ l/km}$ más desgaste variable), reportando ahorro total solo cuando *TraxCopilot* reduce el número de unidades activas en un turno.

---

## 2. KPIs de Personas, Seguridad Vial y Experiencia de Usuario

Alineados con **ISO 39001**, la **NOM-087-SCT-2-2017**, la Ley Federal del Trabajo (**LFT**) y la meta corporativa de satisfacción de clientes.

| KPI | Fórmula Medible | Línea Base TRAXION (2025) | Meta MVP (TRL 5) | Validación en Entorno Relevante |
| :--- | :--- | :--- | :--- | :--- |
| **Cumplimiento Estricto NOM-087 y LFT** | $\frac{\text{Rutas sin infracción de conducción/descanso}}{\text{Total rutas}} \times 100$ | Monitoreo obligatorio de NOM-087-SCT-2-2017 y jornadas LFT; $5$ unidades certificadas en ISO 39001. | $100\%$ (regla dura bloqueante en el motor). | Pruebas de estrés con turnos extendidos/dobles donde el solver rechaza o reasigna operadores automáticamente. |
| **Índice de Estandarización de Ruta (Score $0\text{--}100$)** | Promedio ponderado de reglas cumplidas (radio caminata, tiempo a bordo, ventana de llegada, zonas seguras). | Sin criterio unificado entre *Tour Solver*, *FICO* y diseño manual regional. | $\ge 90 / 100$ en todas las rutas generadas (vs. línea base manual). | Ejecutar el auditor *As-Is* sobre un set de rutas diseñadas manualmente y comparar el puntaje antes y después. |
| **Puntualidad Teórica en Ventana de Turno (OTIF)** | $\frac{\text{Rutas con ETA } \ge 15\text{ min antes de entrada}}{\text{Total rutas}} \times 100$ | NPS consolidado en $55\%$ frente a una meta de $66\%$. | $\ge 98\%$ con tráfico horario histórico (hora pico). | Simulación de tiempos de viaje usando matriz de tráfico real en horarios de entrada (ej. $06:00$, $14:00$, $22:00\text{ h}$). |
| **Cumplimiento de Radio de Caminata Máximo** | $\frac{\text{Pasajeros asignados a parada } \le 600\text{ m}}{\text{Total pasajeros}} \times 100$ | Variable clave reportada en *Tour Solver* (radio de recolección y usuarios). | $\ge 95\%$ dentro del radio definido por la plantilla del cliente. | Medición geoespacial real (distancia peatonal/haversine en PostGIS o API) entre domicilio y parada asignada. |

---

## 3. KPIs de Planeta y Sostenibilidad (ASG)

Vinculados directamente al inventario de emisiones verificado bajo **ISO 14064 / GHG Protocol** y al programa de soluciones sostenibles con clientes.

| KPI | Fórmula Medible | Línea Base TRAXION (2025) | Meta MVP (TRL 5) | Validación en Entorno Relevante |
| :--- | :--- | :--- | :--- | :--- |
| **Intensidad de Carbono por Pasajero-Km** | $\frac{\text{gCO}_2\text{e totales de la ruta}}{\sum (\text{Pasajeros} \times \text{Km})}$ | $18.72\text{ gCO}_2\text{e/pasajero-km}$ en Movilidad de Personas ($720.1\text{ gCO}_2\text{e/km}$ promedio flota). | $-8\%$ a $-12\%$ respecto a la intensidad de la ruta no estandarizada. | Cálculo automático en tiempo real usando el consumo estimado de combustible y la ocupación efectiva por tramo. |
| **Emisiones Evitadas Acumuladas ($\text{tCO}_2\text{e}$)** | $\Delta\text{Km evitados} \times \text{Factor de emisión vehicular}$ | FICO evitó $1,608\text{ tCO}_2\text{e}$ en 2025; Alcance 1 móvil: $561,423\text{ tCO}_2\text{e}$. | Cuantificación auditable en $100\%$ de los escenarios simulados. | Exportación de reporte de emisiones por cliente compatible con cuestionarios ASG y metodología GHG Protocol. |
| **Tasa de Detección de Rutas Electrificables** | $\frac{\text{Rutas marcadas viables EV}}{\text{Total rutas evaluadas}} \times 100$ | Inversión de $\sim$MXN $10\text{ M}$ en infraestructura EV/solar; evaluación de EV en rutas viables. | Identificación automática del $100\%$ de circuitos urbanos $< 120\text{ km/día}$ con retorno a base. | Regla automática de clasificación que etiqueta rutas candidatas a flota eléctrica para el equipo comercial/sostenibilidad. |

---

## 4. KPIs Técnicos y de Gobernanza de IA (Exigencia TRL 5)

Validan la confiabilidad del motor en entorno relevante, su velocidad y el apego a la **Política de IA Responsable** y al modelo horizontal **Tecnología como Servicio (TaaS)**.

| KPI | Fórmula / Criterio Medible | Referencia TRAXION (2025) | Meta MVP (TRL 5) | Cómo Demostrarlo en el Hackathon |
| :--- | :--- | :--- | :--- | :--- |
| **Precisión de Traducción de Reglas del Copiloto IA** | $\frac{\text{Reglas en lenguaje natural convertidas sin error a JSON}}{\text{Total pruebas}} \times 100$ | Política de IA Responsable: integridad de modelos, validación y cero sesgos. | $\ge 95\%$ en un banco de $20\text{--}30$ instrucciones operativas reales. | Batería automatizada de pruebas (*unit tests*) con validación de esquema (Pydantic / JSON Schema) y rechazo de ambigüedades. |
| **Tasa de Alucinación Geoespacial / Matemática** | $\%$ de distancias, tiempos o capacidades inventadas por el LLM. | Política de IA Responsable y control operativo. | $0\%$ (el LLM nunca calcula rutas; solo traduce reglas y redacta explicaciones). | Evidencia de arquitectura desacoplada: logs donde todas las distancias provienen del solver/API de mapas. |
| **Tiempo de Cómputo de Re-planeación** | Segundos desde carga de demanda hasta solución óptima + explicación. | Agilidad operativa para $+400$ clientes y cambios diarios de turno. | $< 15\text{ s}$ para $300$ pasajeros / $10\text{--}15$ unidades; $< 60\text{ s}$ para $1,000$ pasajeros. | Cronómetro visible en la demo en vivo al cargar el CSV y agregar una restricción nueva. |
| **Trazabilidad y Privacidad de Datos (ARCO / SGSI)** | $\%$ de ejecuciones con bitácora auditable + anonimización de PII. | Política de Protección de Datos (ARCO), separación entrenamiento/producción, NIST / ISO 27001. | $100\%$ (solo IDs anonimizados + coordenadas aproximadas; cero datos a entrenamiento). | Mostrar registro de auditoría (*quién aprobó, qué regla aplicó, timestamp*) y el payload anonimizado hacia la API de IA. |
| **Interoperabilidad TaaS (Formato de Salida)** | Capacidad de exportar manifiestos listos para consumo externo. | Modelo horizontal **TaaS** y ecosistema *ETA App / Bustracker / Schools App*. | $100\%$ exportación en JSON/GeoJSON/CSV estándar vía API REST. | Botón funcional de descarga GeoJSON/CSV y documentación OpenAPI (Swagger) lista para conectar a *Bustracker* / *ETA App*. |

---

## 5. Protocolo de Validación TRL 5 y Proyección de Escalamiento

Para sostener ante el jurado que **TraxCopilot** alcanza nivel **TRL 5**, se ejecuta el siguiente protocolo previo al pitch:

1. **Entorno relevante real:** Escenario con $300$ empleados simulados en un corredor industrial real (ej. Puebla, Toluca o Bajío), $2$ patios de salida, $3$ turnos y cartografía/tráfico reales (OSRM o Google Routes).
2. **Comparativa controlada (*Baseline* vs. *TraxCopilot*):** Evaluar primero rutas "artesanales" (paradas con radio $> 1\text{ km}$, camiones al $55\%$ de ocupación y un turno con infracción NOM-087) y contrastarlas contra la salida estandarizada del MVP.
3. **Proyección de impacto a escala TRAXION (*Business Case*):**
   * Elevar la adopción de optimización del **$32.9\%$ actual al $70\%$** en el alcance actual de FICO más que duplica el impacto documentado: de $1.9\text{ M km}$ y $1,608\text{ tCO}_2\text{e}$ a **$\sim 4.0\text{ M km}$** y **$\sim 3,420\text{ tCO}_2\text{e}$ evitados**.
   * Reducir entre **$1\%$ y $2\%$** de kilómetros improductivos sobre los $475.3$ millones de km anuales de Movilidad de Personas representa entre **$4.75$ y $9.5$ millones de km menos al año**, liberando entre **$1.16$ y $2.32$ millones de litros de diésel** ($\sim 3,100$ a $6,200\text{ tCO}_2\text{e}$) y conteniendo el alza de $19.8\%$ en mantenimiento.