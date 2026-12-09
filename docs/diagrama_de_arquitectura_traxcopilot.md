# Arquitectura del Sistema — TraxCopilot (MVP TRL 5)

**Proyecto:** *TraxCopilot* (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION)  
**Nivel de Madurez Objetivo:** MVP — TRL 5 (*Tecnología validada en entorno relevante*)  
**Modelo Corporativo:** Tecnología como Servicio (**TaaS**) con arquitectura desacoplada (*Motor Determinista + IA Explicable*).

---

## 1. Diagrama de Arquitectura de Componentes

La arquitectura separa estrictamente el **cálculo geoespacial y matemático** (determinista, $0\%$ alucinación) de la **capa de IA generativa** (traducción de reglas y explicación en lenguaje natural), garantizando privacidad de datos (ARCO) y cumplimiento bloqueante de la **NOM-087-SCT-2-2017**.

```mermaid
flowchart TB
    subgraph Users["Actores del Sistema (RBAC)"]
        U1["Planeador de Rutas"]
        U2["Supervisor de Operaciones"]
        U3["Comercial / Sostenibilidad / Fundación"]
    end

    subgraph Frontend["Capa de Presentación (React + Leaflet / Mapbox)"]
        UI1["Carga CSV y Selector de Plantillas"]
        UI2["Mapa Interactivo Antes vs. Después"]
        UI3["Chat Copiloto IA y Panel de Reglas"]
        UI4["Flujo Human-in-the-Loop y 4 Tarjetas KPI"]
    end

    subgraph Backend["Backend Modular — Python / FastAPI (API TaaS)"]
        GW["API Gateway + Auth RBAC"]
        
        subgraph Privacy["Módulo de Privacidad (ARCO / ISO 27001)"]
            ANON["Anonimizador PII Drop<br/>(token_pasajero + nodo vial)"]
        end

        subgraph Core["Motor Determinista (0% Alucinación)"]
            TPL["Gestor de Plantillas JSON<br/>(Reglas Duras vs. Blandas)"]
            AUD["Auditor As-Is<br/>(Score 0-100)"]
            CLU["Clustering Geoespacial<br/>(scikit-learn / PostGIS)"]
            VRP["Solver CVRPTW<br/>(Google OR-Tools)"]
            NOM["Validador Bloqueante<br/>(NOM-087 / LFT / ISO 39001)"]
            MET["Motor Financiero y ASG<br/>(MXN, Diésel, CO2e, EV)"]
        end

        subgraph AI["Capa de IA Explicable (Desacoplada)"]
            PARSE["Endpoint /parse-rules<br/>+ Validador Pydantic"]
            EXPL["Endpoint /explain-route<br/>(Solo métricas, sin PII)"]
        end

        subgraph Export["Interoperabilidad TaaS"]
            TAAS["Exportador OpenAPI / Swagger<br/>(CSV / JSON / GeoJSON)"]
        end
    end

    subgraph Data["Capa de Persistencia"]
        DB[("PostgreSQL + PostGIS<br/>(Demanda anonimizada, rutas, plantillas)")]
        LOG[("Bitácora de Auditoría IA<br/>(Decisiones, motivos, versiones)")]
    end

    subgraph External["Servicios Externos y Ecosistema TRAXION"]
        MAPS["Motor Cartográfico y Tráfico<br/>(OSRM / Google Routes API)"]
        LLM["API LLM<br/>(Structured Outputs, Cero Retención)"]
        ECO["Ecosistema Operativo TRAXION<br/>(ETA App, Schools App, Bustracker, SIGI)"]
    end

    Users --> Frontend
    Frontend <--> GW
    GW --> ANON
    GW --> TPL
    GW --> AUD
    GW --> PARSE
    GW --> EXPL
    GW --> TAAS

    ANON --> DB
    TPL --> DB
    AUD <--> MAPS
    PARSE <--> LLM
    PARSE --> TPL
    TPL --> CLU
    CLU --> VRP
    VRP <--> MAPS
    VRP --> NOM
    NOM --> MET
    MET --> DB
    MET --> EXPL
    EXPL <--> LLM
    GW --> LOG
    TAAS --> ECO
```

---

## 2. Diagrama de Secuencia: Desacoplamiento IA vs. Motor Determinista

Este diagrama demuestra cómo el sistema garantiza **$0\%$ de alucinación matemática**, **cero exposición de PII** y **control humano obligatorio (*Human-in-the-Loop*)**.

```mermaid
sequenceDiagram
    actor Planeador
    participant UI as Frontend (React)
    participant API as Backend (FastAPI)
    participant LLM as API LLM (Zero Retention)
    participant Solver as OR-Tools + Validador NOM-087
    participant Maps as OSRM / Google Routes

    Planeador->>UI: Escribe regla local en lenguaje natural
    UI->>API: POST /parse-rules (texto sin PII)
    API->>LLM: Solicita Structured Output (JSON)
    LLM-->>API: Retorna regla en JSON + confianza
    API->>API: Valida esquema (Pydantic) vs. Reglas Duras (NOM-087)
    API-->>UI: Tarjeta de regla validada para confirmación

    Planeador->>UI: Confirma regla y ejecuta "Generar Rutas"
    UI->>API: POST /optimize-routes
    API->>Maps: Consulta matriz de distancias y tráfico real
    Maps-->>API: Tiempos y distancias exactas
    API->>Solver: Ejecuta Clustering + CVRPTW + Validador NOM-087
    Solver-->>API: Rutas 100% factibles + KPIs (MXN, CO2e, EV)

    API->>LLM: POST /explain-route (solo resumen numérico, sin PII)
    LLM-->>API: Explicación en español claro por ruta
    API-->>UI: Mapa Antes vs. Después + Explicación IA (< 15 s)

    Planeador->>UI: Aprueba ruta (o rechaza con motivo)
    UI->>API: Registra decisión en Bitácora de Auditoría
    API-->>UI: Habilita exportación TaaS (CSV / GeoJSON)
```

---

## 3. Stack Tecnológico y Responsabilidades

| Capa | Componente | Tecnología Propuesta (MVP TRL 5) | Responsabilidad Principal | Requerimiento / KPI Asociado |
| :--- | :--- | :--- | :--- | :--- |
| **Presentación** | Web App Interactiva | React + Tailwind CSS + Leaflet / Mapbox | Visualización de mapas *Antes vs. Después*, carga de CSV, chat copiloto y tarjetas KPI. | Usabilidad, adopción $\ge 70\%$ |
| **Backend / API** | Orquestador de Servicios | Python 3.11+ / FastAPI / Pydantic | Gestión de endpoints REST, RBAC, validación estricta de esquemas y documentación Swagger. | RNF-05 (Interoperabilidad TaaS) |
| **Privacidad** | Anonimizador de Demanda | Módulo Python (Hash / Tokenización) | Eliminación de PII en memoria antes de persistir y proyección al nodo vial cercano. | RF-01, RNF-04 (ARCO / ISO 27001) |
| **Optimización** | Clustering y Ruteo VRP | `scikit-learn` + **Google OR-Tools** | Agrupación de paradas ($\le 600\text{ m}$), asignación de flota y minimización de km en vacío. | RF-04, RF-05, RNF-03 ($< 15\text{ s}$) |
| **Normatividad** | Validador NOM-087 | Motor de reglas determinista (Python) | Bloqueo automático de jornadas o encadenamientos que violen tiempos de descanso. | RF-06 ($100\%$ NOM-087) |
| **Cartografía** | Distancias y Tráfico | OSRM / Google Routes API | Cálculo real de distancias peatonales, tiempos de traslado por horario y geocercas. | RNF-01 ($0\%$ alucinación) |
| **IA Explicable** | Copiloto de Reglas y Explicación | LLM con *Structured Outputs* | Traducción de lenguaje natural a JSON (`/parse-rules`) y justificación (`/explain-route`). | RF-07, RF-08, RNF-02 ($\ge 95\%$ precisión) |
| **Persistencia** | Base Geoespacial y Auditoría | PostgreSQL + PostGIS | Almacenamiento de escenarios, plantillas versionadas y bitácora *human-in-the-loop*. | Trazabilidad $100\%$ |

---

## 4. Principios de Diseño Arquitectónico (ADRs)

1. **Desacoplamiento Determinista vs. Generativo:** El LLM tiene prohibido calcular distancias, capacidades o tiempos. Toda métrica operativa, financiera (MXN $16.7/\text{km}$, $4.10\text{ km/l}$) y ambiental ($18.72\text{ gCO}_2\text{e}/\text{pasajero-km}$) nace del solver determinista y la API cartográfica.
2. **Privacidad por Diseño (ARCO / SGSI):** Los datos personales nunca se almacenan en base de datos ni se envían a APIs de terceros. La configuración del LLM opera bajo política de cero retención y cero reentrenamiento.
3. **Plantillas Desacopladas del Motor (Extensibilidad):** Las reglas de *Planta Industrial*, *Corporativo*, *Escolar* y *Movilidad con Causa* residen en archivos JSON versionados. Cambiar de un objetivo comercial (minimizar costo) a uno social (maximizar beneficiarios) no requiere modificar el código del solver.
4. **Preparado para Escalamiento TaaS (TRL 5 $\rightarrow$ TRL 8):** Al exponer manifiestos y geocercas mediante API REST estándar (`JSON` / `GeoJSON` / `CSV`), el MVP puede integrarse en Fase 2 directamente con *ETA App*, *Schools App*, *Bustracker* y telemetría en tiempo real sin rediseñar el núcleo.