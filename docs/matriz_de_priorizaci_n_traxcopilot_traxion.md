# Matriz de Priorización — TraxCopilot (MVP TRL 5)

**Proyecto:** *TraxCopilot* (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION)

**Nivel de Madurez Objetivo:** MVP — TRL 5 (*Tecnología validada en entorno relevante*)

**Propósito:** Priorizar los casos de uso (`CU-01` a `CU-09`) y requerimientos funcionales (`RF-01` a `RF-11`) para maximizar el impacto frente al jurado del hackathon dentro de un horizonte de desarrollo de $24\text{--}48\text{ horas}$.

---

## 1. Metodología y Criterios de Evaluación

Cada caso de uso se evalúa en una escala de $1$ (muy bajo) a $5$ (muy alto) bajo cuatro criterios ponderados, alineados con los pilares estratégicos de TRAXION (*Rentabilidad, Personas, Planeta y Gobernanza*) y la viabilidad técnica del hackathon:

| Criterio | Peso | Qué evalúa |
| :--- | :---: | :--- |
| **1. Impacto en Negocio y Rentabilidad** | $30\%$ | Contribución directa a reducir el costo/km (MXN $16.7/\text{km}$), kilómetros en vacío y mantenimiento en el segmento que genera el $54\%$ del EBITDA. |
| **2. Adopción y Estandarización** | $25\%$ | Capacidad para unificar criterios entre regiones y cerrar la brecha del $32.9\%$ de adopción actual de rutas optimizadas. |
| **3. Cumplimiento Normativo y ASG** | $20\%$ | Apego a NOM-087-SCT-2-2017, ISO 39001, Política de IA Responsable (*human-in-the-loop*), derechos ARCO y medición de $\text{CO}_2\text{e}$. |
| **4. Factibilidad Técnica en Hackathon** | $25\%$ | Facilidad de implementación y demostración en vivo sin dependencias bloqueantes en $24\text{--}48\text{ horas}$. |

**Fórmula de Puntaje Ponderado ($P$):**
$$P = 0.30(C_1) + 0.25(C_2) + 0.20(C_3) + 0.25(C_4)$$

---

## 2. Matriz de Priorización Cuantitativa (Casos de Uso)

| ID | Caso de Uso | Negocio ($30\%$) | Adopción ($25\%$) | Normativo / ASG ($20\%$) | Factibilidad ($25\%$) | Puntaje ($1\text{--}5$) | Esfuerzo Técnico | Prioridad MoSCoW | Sprint Hackathon |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **CU-05** | Generar y optimizar rutas con validación NOM-087 (`RF-04, 05, 06`) | $5$ | $5$ | $5$ | $3$ | **$4.50$** | Alto | **Must** | Sprint 1 (Core) |
| **CU-02** | Seleccionar y gestionar plantilla de estándares (`RF-02`) | $4$ | $5$ | $4$ | $5$ | **$4.50$** | Bajo | **Must** | Sprint 1 (Core) |
| **CU-06** | Revisar explicación IA y aprobar/rechazar rutas (`RF-08`) | $4$ | $5$ | $5$ | $4$ | **$4.45$** | Medio | **Must** | Sprint 2 (IA) |
| **CU-07** | Evaluar impacto financiero, operativo y ASG (`RF-09`) | $5$ | $4$ | $5$ | $4$ | **$4.50$** | Bajo | **Must** | Sprint 2 (Demo) |
| **CU-03** | Auditar rutas operativas actuales *As-Is* (`RF-03`) | $4$ | $5$ | $4$ | $4$ | **$4.25$** | Medio | **Must** | Sprint 1 (Core) |
| **CU-04** | Traducir reglas en lenguaje natural — Copiloto IA (`RF-07`) | $4$ | $5$ | $4$ | $4$ | **$4.25$** | Medio | **Must** | Sprint 2 (IA) |
| **CU-01** | Cargar y anonimizar padrón de demanda (`RF-01`) | $3$ | $4$ | $5$ | $5$ | **$4.15$** | Bajo | **Must** | Sprint 1 (Core) |
| **CU-08** | Exportar manifiestos y geocercas vía TaaS (`RF-10`) | $3$ | $3$ | $3$ | $4$ | **$3.25$** | Bajo | **Should** | Sprint 3 (Cierre) |
| **CU-09** | Planear ruta social "Movilidad con Causa" (`RF-11`) | $2$ | $3$ | $5$ | $4$ | **$3.35$** | Bajo | **Could** | Sprint 3 (Bonus) |

---

## 3. Clasificación por Cuadrantes (Impacto vs. Esfuerzo)

### Cuadrante 1: Victorias Rápidas (*Alto Impacto / Bajo-Medio Esfuerzo*) — **Hacer Primero**
* **`CU-01` (Ingesta y Anonimización):** Base indispensable para cargar el CSV de $300$ pasajeros y demostrar cumplimiento ARCO desde el segundo uno.
* **`CU-02` (Plantillas de Estándares):** Resuelve directamente el enunciado del reto (*criterios estandarizados*) mediante archivos JSON preconfigurados.
* **`CU-03` (Auditoría *As-Is*):** Genera el mayor impacto visual en el pitch al calificar con un *Score ($0\text{--}100$)* las fallas de una ruta manual.
* **`CU-07` (Tablero Financiero y ASG):** Traduce la optimización a lenguaje ejecutivo (ahorro en MXN, litros de diésel y $\text{tCO}_2\text{e}$).

### Cuadrante 2: Proyectos Estratégicos Core (*Alto Impacto / Medio-Alto Esfuerzo*) — **El Corazón del MVP**
* **`CU-05` (Motor VRP + Validador NOM-087):** Es la pieza técnica más exigente (clustering + OR-Tools + distancias reales), pero garantiza $0\%$ alucinación matemática y $100\%$ cumplimiento normativo.
* **`CU-04` (Copiloto IA de Reglas)** y **`CU-06` (Explicabilidad *Human-in-the-Loop*):** Son el diferenciador ganador que ataca la brecha del $32.9\%$ de adopción de FICO.

### Cuadrante 3: Diferenciadores de Cierre (*Impacto Moderado / Bajo Esfuerzo*) — **Si el tiempo lo permite**
* **`CU-08` (Exportación TaaS):** Un botón de descarga CSV/GeoJSON y documentación Swagger toman poco tiempo y validan la integración con *ETA App* y *Bustracker*.
* **`CU-09` (Modo "Movilidad con Causa"):** Reutiliza el mismo motor cambiando solo la plantilla JSON; tiene un alto valor emocional y estratégico ante un jurado de **Fundación TRAXIÓN y Bécalos**.

### Cuadrante 4: Fuera de Alcance del MVP (*Won't Have* — Roadmap Fase 2 / TRL 6–8)
* Ingesta en tiempo real de telemetría GPS y sensores de fatiga de las $8,516$ unidades.
* Integración bidireccional productiva con ERP, nómina y facturación.
* Extensión de plantillas a **Movilidad de Carga** (FTL/LTL, materiales peligrosos, cruces fronterizos) y **Última Milla** (Redpack).

---

## 4. Ruta Crítica de Desarrollo (Plan de Sprints para el Hackathon)

Para asegurar una demo funcional sin riesgos de último minuto, el equipo debe ejecutar el MVP en tres bloques secuenciales:

1. **Sprint 1 — Cimientos y Motor Determinista (Horas $0\text{--}14$):**
   * Implementar `CU-01` (carga de CSV sintético de $300$ pasajeros), `CU-02` (plantillas JSON), `CU-03` (auditor *As-Is*) y `CU-05` (clustering + OR-Tools + validador NOM-087).
   * *Hito de control:* Mapa funcionando con rutas "Antes vs. Después" calculadas de forma determinista.
2. **Sprint 2 — Capa de IA Explicable y Tablero Ejecutivo (Horas $14\text{--}28$):**
   * Implementar `CU-04` (endpoint `/parse-rules` con validación Pydantic), `CU-06` (endpoint `/explain-route` + flujo de aprobación/rechazo con catálogo de motivos) y `CU-07` (4 tarjetas KPI en tiempo real).
   * *Hito de control:* Flujo completo *end-to-end* listo para ensayar el pitch.
3. **Sprint 3 — Interoperabilidad, Modo Social y Pulido (Horas $28\text{--}36$):**
   * Agregar `CU-08` (descarga GeoJSON/CSV + Swagger) y `CU-09` (plantilla *Transporte con Causa*).
   * Ejecutar pruebas de estrés (tiempo de respuesta $<15\text{ s}$ y $0$ infracciones NOM-087) y preparar respaldo en video de la demo.