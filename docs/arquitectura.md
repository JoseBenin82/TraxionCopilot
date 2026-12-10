# Arquitectura del Sistema — TraxCopilot

Documento técnico de la arquitectura implementada actualmente en **TraxCopilot** (Estandarizador Inteligente de Rutas para Movilidad de Personas — LIPU by TRAXION).

---

## 1. Visión General y Principios de Diseño

TraxCopilot sigue una arquitectura desacoplada de **tres pilares** orientada a garantizar exactitud matemática, cumplimiento normativo y privacidad de datos desde el diseño:

1. **Motor Determinista (`0%` alucinación matemática):** Todos los cálculos geoespaciales, agrupaciones de paradas, asignación de flota desde patios, ruteo CVRPTW, validación bloqueante de fatiga y seguridad vial (**NOM-087-SCT-2-2017**, **LFT**, **ISO 39001**) y métricas financieras/ASG se ejecutan exclusivamente mediante código determinista (`scikit-learn`, `Google OR-Tools` y adaptador cartográfico).
2. **Copiloto IA Explicable y Agente Conversacional sin PII:** La IA nunca calcula rutas, distancias ni coordenadas, y nunca recibe datos personales identificables (PII). Se limita a traducir reglas locales en español a JSON validado (`/parse-rules`), redactar explicaciones de rutas (`/explain-route`) y conversar guiando al planeador sobre datos faltantes y resultados (`/agent/chat`).
3. **Persistencia Geoespacial y Contrato Estricto:** Validación *fail-fast* de configuración y contratos en ambos extremos (`Pydantic v2` + `pydantic-settings` en backend; `Zod v4` en frontend), con almacenamiento en **PostgreSQL 16 + PostGIS 3.4** y repositorio alterno en memoria para pruebas y demos sin contenedor.

---

## 2. Diagrama de Arquitectura Actual

```mermaid
flowchart TB
    subgraph FE["Frontend — React 19 + Vite 8 + Zustand 5 (Dev 5173 / Nginx 8080 / Vercel)"]
        BOOT["inicio.jsx + LimiteErrores + Aplicacion.jsx"]
        TABS["TabTemplate + TabStore (Trax Router / Monitor + Hash URL)"]
        V1["VistaTraxCopilot (8 Etapas + MapaRutasInteractivo lazy)"]
        V2["VistaGobernanzaTrl5 (Monitor KPIs + Bitacora Paginada)"]
        CHAT["WidgetChatCopiloto (Portal Flotante) + PanelChatCopiloto"]
        HOOKS["Hooks: useSesionRbac, useFlujoTraxCopilot, useChatCopiloto, usePaginacion"]
        FESVC["Servicios HTTP + Validacion Zod v4 + Proxy /api (Vite o Nginx)"]
        BOOT --> TABS
        TABS --> V1
        TABS --> V2
        V1 --> CHAT
        V1 --> HOOKS
        V2 --> HOOKS
        CHAT --> HOOKS
        HOOKS --> FESVC
    end

    subgraph BE["Backend — FastAPI + Uvicorn (Puerto 8000 / PORT dinamico)"]
        API["10 Routers REST bajo /api/v1"]
        SEC["Seguridad: JWT HS256 (RBAC) + DetectorPrivacidadArco"]
        SVC["Servicios de Negocio: Demanda, Plantillas, As-Is, Reglas IA, Optimizacion, Decisiones, Impacto, Gobernanza"]
        VRP["Motor Determinista: scikit-learn + Google OR-Tools + ValidadorNom087Lft"]
        AGENT["Agente Copiloto: Maquina de Estados + TF-IDF/MLP + Resolucion Registros + Caso Traxion"]
        ADAPT["Adaptadores: Cartografia, CopilotoLlm, Geocodificacion"]
        REPO["RepositorioTraxCopilot (ABC): RepositorioPostgis / RepositorioMemoria"]

        API --> SEC
        SEC --> SVC
        SEC --> AGENT
        SVC --> VRP
        SVC --> ADAPT
        SVC --> REPO
        AGENT --> SVC
        AGENT --> ADAPT
        AGENT --> REPO
    end

    subgraph DB["Persistencia — PostgreSQL 16 + PostGIS 3.4 (Puerto 5432)"]
        PG["11 tablas operativas + indices espaciales GIST + 4 plantillas semilla"]
    end

    subgraph EXT["Integraciones Externas Hibridas (Respaldo Determinista Local)"]
        OSRM["OSRM / Google Routes API"]
        LLM["OpenAI / Google Gemini (Cero Retencion)"]
        NOM["Nominatim (Geocodificacion)"]
    end

    FESVC -->|"HTTP/HTTPS JSON + Bearer JWT"| API
    REPO -->|"SQLAlchemy 2.0 + GeoAlchemy2 + psycopg 3"| PG
    ADAPT -->|"Circuit-Breaker 30s + Fallback local"| OSRM
    ADAPT -->|"Structured Outputs + Fallback local"| LLM
    ADAPT -->|"Sin PII en logs + Catalogo colonias"| NOM
```

---

## 3. Arquitectura del Frontend (`frontend/src/`)

Aplicación SPA construida con **React 19** (ES2022+ / JSX, componentes funcionales puros), **Vite 8**, **Zustand 5**, **Leaflet**, **Zod v4**, `react-spinners`, `react-content-loader` e iconos SVG Feather locales (`assets/iconos/`).

| Capa | Ubicación | Responsabilidad |
| :--- | :--- | :--- |
| **Arranque y Resiliencia** | `inicio.jsx`, `Aplicacion.jsx`, `componentes/LimiteErrores.jsx` | Montaje raíz envuelto en límite de errores (`LimiteErrores`) y recuperación automática con enfriamiento ante `vite:preloadError` (chunks obsoletos tras despliegues). |
| **Configuración** | `configuracion/entorno.js` | Validación *fail-fast* de variables `VITE_*` con Zod v4; acepta ruta relativa al mismo origen (`/api/v1` detrás de proxy Vite/Nginx) o URL `http`/`https` sin credenciales. |
| **Constantes** | `constantes/catalogos.js` | Definición de roles RBAC, 8 etapas del flujo (títulos y subtítulos simplificados), motivos de rechazo, sistemas TaaS, zonas restringidas ISO 39001 y escenario demo de Puebla. |
| **Vistas y Pestañas** | `vistas/VistaTraxCopilot.jsx`, `vistas/VistaGobernanzaTrl5.jsx`, `componentes/tabs/` (`TabTemplate.jsx`, `TabIndex.jsx`, `TabViewport.jsx`, `TabStore.js`, `sincronizarHash.js`) | Separación del dashboard en **Trax Router** y **Monitor** con estado en `Zustand` sincronizado al hash de la URL para conservar la pestaña activa al recargar. |
| **Servicios y Contratos** | `servicios/clienteHttp.js`, `servicioTraxCopilot.js`, `servicioAgenteCopiloto.js`, `esquemasApi.js`, `esquemasAgenteCopiloto.js` | Cliente `fetch` con autenticación Bearer JWT, manejo uniforme de errores de dominio y validación de respuestas en tiempo de ejecución con Zod v4. |
| **Custom Hooks** | `hooks/useSesionRbac.js`, `useFlujoTraxCopilot.js`, `useChatCopiloto.js`, `usePaginacion.js` | Separación completa entre estado/fetching y presentación: sesión JWT y cambio de rol, orquestación de las 8 etapas + carga Demo Puebla 1 clic, estado conversacional del agente y ordenamiento/paginación de la bitácora. |
| **Componentes de Dominio** | `EncabezadoOperativo.jsx`, `BarraEtapasFlujo.jsx`, `Etapa*.jsx` (8 vistas), `TarjetaRutaHitl.jsx`, `MapaRutasInteractivo.jsx`, `WidgetChatCopiloto.jsx`, `PanelChatCopiloto.jsx`, `PanelGobernanzaTrl5.jsx` | Vistas desacopladas con *code splitting* (`React.lazy` + `Suspense`) para mapa Leaflet y tablero Balanced Scorecard, barra de etapas compacta numerada (1-8) y widget flotante colapsable (`createPortal`) para el Agente Copiloto. |
| **Componentes UI Atómicos** | `componentes/ui/Icono.jsx`, `Cargador.jsx`, `Esqueletos.jsx`, `GruposKpi.jsx`, `Paginador.jsx` | Iconos vectoriales Feather con máscara CSS, indicadores de carga (`react-spinners`), esqueletos (`react-content-loader`), agrupador visual de KPIs reutilizado en *Monitor* y *Auditoría*, y paginador configurable (10/20/50/100). |
| **Utilidades y Estilos** | `utilidades/formateadores.js`, `utilidades/etapasCompletadas.js`, `estilos/globales.css`, `estilos/chatCopiloto.css` | Formateo `es-MX` (moneda MXN, porcentajes, fechas), cálculo de progreso por etapas, decodificación de polilíneas y hojas de estilo modulares en verde de marca. |

---

## 4. Arquitectura del Backend (`backend/aplicacion/`)

El backend aplica **arquitectura en capas** con **inyección de dependencias** centralizada en `dependencias.py` (`ContenedorServicios`) y fábrica de aplicación en `principal.py` (`crear_aplicacion`). Durante el `lifespan` de FastAPI se ejecuta `repositorio.inicializar_esquema_y_semillas()` para asegurar la extensión PostGIS, las tablas ORM y las 4 plantillas oficiales.

### 4.1 Capas Internas

- **Configuración (`configuracion.py`):** `ConfiguracionAplicacion` basada en `pydantic-settings`. Valida al arranque variables obligatorias (`URL_BASE_DATOS`, `SECRETO_JWT >= 32 caracteres`, `ORIGENES_CORS`), normaliza automáticamente esquemas `postgres://` y `postgresql://` de proveedores gestionados a `postgresql+psycopg://` (psycopg 3) y bloquea URLs HTTP con protocolos distintos de `http`/`https` o credenciales embebidas.
- **Dominio (`dominio/`):** Enumeraciones de estado, roles y perfiles (`enumeraciones.py`), utilidades de geometría vial (`geometria.py`) y polígonos de zonas restringidas ISO 39001 (`zonas_restringidas.py`).
- **Esquemas (`esquemas/`):** Modelos `Pydantic v2` con alias JSON alineados al contrato OpenAPI (`api/api.yaml`) y a los contratos del Agente Copiloto (`agente_copiloto.py`).
- **Seguridad (`seguridad/`):** Emisión y validación de JWT HS256 + `VerificadorRol` (`autenticacion.py`) y detección/descarte de PII ARCO (`privacidad.py`).
- **Servicios de Negocio (`servicios/`):**
  - `servicio_privacidad_demanda.py` — Gestión de escenarios, ingesta CSV/Excel, PII Drop, proyección a nodo vial y aislamiento de errores (conservando turno y colonia de referencia para resolución posterior).
  - `servicio_plantillas.py` — Catálogo de plantillas corporativas, asignación de reglas blandas y flujo de excepciones en ámbar (aprobación `SUPERVISOR`).
  - `servicio_auditoria_as_is.py` — Auditoría de rutas manuales actuales y cálculo del *Score de Estandarización (0-100)*.
  - `servicio_reglas_ia.py` — Traducción de reglas en lenguaje natural vía LLM/local, bloqueo ante PII o conflicto con reglas duras y confirmación humana.
  - `motor_clustering_vrp.py` y `servicio_optimizacion.py` — Clustering geoespacial (`scikit-learn`), solver CVRPTW (`Google OR-Tools` con `time_limit` y `solution_limit` para cumplir SLA `< 15 s` con 300 pax) y etiquetado de rutas candidatas EV (`< 120 km/día`).
  - `validador_nom087.py` — Validador determinista bloqueante de NOM-087-SCT-2-2017, LFT y zonas restringidas ISO 39001.
  - `servicio_decisiones.py` — Explicabilidad de rutas sin PII, ajuste manual de paradas en mapa con revalidación en tiempo real y aprobación/rechazo *Human-in-the-Loop*.
  - `servicio_impacto_exportacion.py` — Cálculo del *Balanced Scorecard* (Operación, Finanzas separando ahorro marginal vs. ahorro total, Personas, Planeta ASG bajo GHG Protocol e Impacto Social), exportación `CSV`/`JSON`/`GeoJSON` y publicación TaaS con bloqueo si el escenario no está `APROBADO`.
  - `servicio_gobernanza.py` — Bitácora auditable con hashes SHA-256 (hasta 200 eventos por consulta, global o filtrada por escenario) y cálculo agregado de KPIs del servicio.
- **Repositorios (`repositorios/`):** Interfaz abstracta `RepositorioTraxCopilot` (`interfaz.py`), modelos ORM SQLAlchemy/GeoAlchemy2 (`modelos_orm.py`), semillas oficiales (`plantillas_iniciales.py`), implementación productiva `RepositorioPostgis` (`repositorio_postgis.py`) e implementación en memoria `RepositorioMemoria` (`repositorio_memoria.py`, usable en `pytest` y en `ejecutar_demo_memoria.py`).

### 4.2 Mapa de Routers y Endpoints REST (`/api/v1`)

| Router | Endpoints principales |
| :--- | :--- |
| `sistema.py` | `GET /health` |
| `autenticacion.py` | `POST /auth/token` |
| `escenarios.py` | `GET /scenarios`, `POST /scenarios`, `GET /scenarios/{scenario_id}`, `POST /scenarios/{scenario_id}/demand`, `GET /scenarios/{scenario_id}/demand/errors` |
| `plantillas.py` | `GET /templates`, `POST /templates`, `GET /templates/{template_id}`, `PUT /scenarios/{scenario_id}/template`, `POST /scenarios/{scenario_id}/template/exceptions/{exception_id}/approve` |
| `auditoria.py` | `POST /scenarios/{scenario_id}/audit-as-is`, `GET /scenarios/{scenario_id}/audit-as-is` |
| `copiloto_ia.py` | `POST /parse-rules`, `GET /scenarios/{scenario_id}/rules`, `POST /scenarios/{scenario_id}/rules/{rule_id}/confirm`, `POST /explain-route` |
| `optimizacion.py` | `POST /optimize-routes`, `GET /scenarios/{scenario_id}/routes`, `GET /scenarios/{scenario_id}/routes/{route_id}`, `PATCH /scenarios/{scenario_id}/routes/{route_id}/stops`, `POST /scenarios/{scenario_id}/routes/{route_id}/decision`, `POST /scenarios/{scenario_id}/approve` |
| `impacto_exportacion.py` | `GET /scenarios/{scenario_id}/impact-dashboard`, `GET /scenarios/{scenario_id}/impact-report`, `GET /scenarios/{scenario_id}/export/manifest`, `GET /scenarios/{scenario_id}/export/geojson`, `GET /scenarios/{scenario_id}/export/fleet-summary`, `POST /scenarios/{scenario_id}/publish-taas` |
| `gobernanza.py` | `GET /audit-logs`, `GET /kpis/service` |
| `agente_copiloto.py` | `POST /scenarios/{scenario_id}/agent/chat`, `POST /demo/caso-traxion` |

---

## 5. Módulo Agente Copiloto Conversacional (`servicios/agente_copiloto/`)

Integrado en `rutas/agente_copiloto.py` y expuesto en el frontend mediante el widget flotante `WidgetChatCopiloto.jsx` + `PanelChatCopiloto.jsx` dentro de `VistaTraxCopilot.jsx`, este módulo aplica la regla **"el código decide; el agente solo conversa"**:

```mermaid
flowchart LR
    MSG["Mensaje / Accion del Planeador"] --> P1["capa_procesamiento.py (Normalizacion)"]
    P1 --> P2["capa_inteligencia.py + capa_datos.py (Reglas + TF-IDF + MLP, umbral 0.6)"]
    P2 --> P3["capa_respuesta.py + servicio_agente.py (Maquina de Estados)"]
    P3 --> Q["cuestionario_servicio.py (6 datos obligatorios)"]
    P3 --> R["resolucion_registros.py (Nominatim / catalogo_colonias / Exclusion)"]
    P3 --> O["revision_optimizacion.py + evaluacion_reglas.py (Semaforo Verde/Amarillo/Rojo)"]
    P3 --> I["redaccion_impacto.py + redaccion_mensajes.py (Lee ServicioImpactoExportacion sin inventar cifras)"]
```

- **Gestión de estado por escenario:** `estado_agente.py` y `sesion_agente.py` (`AlmacenSesionesAgente`) conservan el avance del cuestionario, filas pendientes, filas excluidas y banderas de riesgo por ubicación aproximada. Actualmente las sesiones se almacenan en memoria del proceso (pendiente persistencia en PostgreSQL).
- **Detección y resolución de registros incompletos:** `registros_pendientes.py` y `resolucion_registros.py` permiten resolver filas sin coordenadas ofreciendo 3 vías explícitas: capturar dirección vía `AdaptadorGeocodificacion` (Nominatim), usar centroide de colonia (`catalogo_colonias.py`) marcando bandera de riesgo, o excluir el registro para atención del coordinador.
- **Semáforo normativo:** `evaluacion_reglas.py` clasifica el resultado en **Verde** (todo cumple), **Amarillo** (regla blanda requiere excepción de `SUPERVISOR`) o **Rojo** (regla dura bloquea la operación).
- **Caso Traxión reproducible:** `caso_traxion_chalco.py` y `servicio_caso_traxion.py` ejecutan el escenario Chalco -> Cuautitlán Izcalli (`POST /api/v1/demo/caso-traxion`, 52 colaboradores) devolviendo unidades, paradas, tiempo máximo a bordo, preguntas del agente y semáforo calculados en vivo por el motor.

---

## 6. Modelo de Datos y Persistencia (`db/init.sql`)

La base de datos forma parte de la orquestación de `docker-compose.yml` (imagen `postgis/postgis:16-3.4`, contenedor `traxcopilot_postgis`, volumen persistente `datos_postgis`). Al iniciar por primera vez ejecuta `db/init.sql` (idempotente y sincronizado con `modelos_orm.py`, verificado por pruebas automatizadas).

```mermaid
erDiagram
    plantillas_estandar ||--o{ escenarios : "asignada a"
    escenarios ||--o{ pasajeros_anonimizados : "contiene"
    escenarios ||--o{ errores_demanda : "aisla"
    escenarios ||--o{ excepciones_plantilla : "solicita"
    escenarios ||--o| auditorias_as_is : "evalua"
    escenarios ||--o{ reglas_escenario : "aplica"
    escenarios ||--o{ rutas_optimizadas : "genera"
    escenarios ||--o| explicaciones_ruta : "explica"
    escenarios ||--o{ bitacora_auditoria : "registra"
    escenarios ||--o{ computos_optimizacion : "mide"
```

### Tablas Operativas (11 tablas + extensión `postgis`)

| Tabla | Propósito principal | Características clave |
| :--- | :--- | :--- |
| `plantillas_estandar` | Catálogo versionado de estándares corporativos | Semilla inicial con `TPL-IND-01`, `TPL-CORP-01`, `TPL-ESC-01` y `TPL-CAUSA-01` (`JSONB`). |
| `escenarios` | Escenarios de planeación, destino, estado y cumplimiento NOM-087 | `geometria_destino geometry(POINT, 4326)` con índice espacial `GIST`. |
| `pasajeros_anonimizados` | Demanda sin PII (`token_pasajero`, turno y nodo vial) | `geometria_nodo geometry(POINT, 4326)` con índice espacial `GIST`. |
| `errores_demanda` | Filas inválidas o incompletas aisladas en ingesta | Contenido sanitizado (conservando turno y colonia de referencia) para descarga CSV y resolución por el agente. |
| `excepciones_plantilla` | Solicitudes de excepción en ámbar sobre reglas blandas | Flujo de autorización por `SUPERVISOR` / `ADMIN_TAAS`. |
| `auditorias_as_is` | Resultado de auditoría de rutas manuales actuales | Score `0-100`, brechas y hallazgos georreferenciados (`JSONB`). |
| `reglas_escenario` | Reglas locales traducidas por el Copiloto IA y confirmadas | Estado de validación y parámetros estructurados (`JSONB`). |
| `rutas_optimizadas` | Planes de ruta generados por OR-Tools por turno | Bandera `candidata_ev` y paradas/horarios/métricas (`JSONB`). |
| `explicaciones_ruta` | Resumen ejecutivo y explicaciones en español por ruta | Generadas sin PII (`JSONB`). |
| `bitacora_auditoria` | Trazabilidad inmutable de eventos y decisiones HITL | Hashes `SHA-256`, actor, rol y verificación `pii_free_verified`. |
| `computos_optimizacion` | Métricas de rendimiento del solver por escenario | Cantidad de pasajeros y tiempo de cómputo en segundos. |

---

## 7. Seguridad, Privacidad ARCO y Quality Gates

### 7.1 Control de Acceso por Roles (RBAC — JWT HS256)

| Rol | Capacidades autorizadas |
| :--- | :--- |
| `PLANEADOR` | Crear escenarios, cargar demanda, asignar plantillas, usar Copiloto IA y Agente conversacional, optimizar y aprobar/rechazar rutas. |
| `SUPERVISOR` | Todas las de planeación más autorización de excepciones en ámbar y publicación hacia el ecosistema TaaS. |
| `COMERCIAL_CSO` | Consulta de escenarios, tablero financiero, emisiones GHG Protocol, rutas EV y bitácora. |
| `ADMIN_TAAS` | Administración del catálogo maestro de plantillas, excepciones, publicación TaaS y auditoría integral. |
| `FUNDACION_TRAXION` | Operación de escenarios sociales bajo la plantilla *Movilidad con Causa*. |
| `SISTEMA_EXTERNO` | Consumo de manifiestos, GeoJSON, resumen de flota y publicación vía API REST TaaS. |

### 7.2 Quality Gates Implementados

| Gate | Etapa / Módulo | Control aplicado en código |
| :---: | :--- | :--- |
| **Gate 1** | Ingesta de demanda | **ARCO / PII Drop:** descarta columnas con datos personales, genera `token_pasajero`, proyecta a nodo vial y aísla filas inválidas. |
| **Gate 2** | Copiloto IA (`/parse-rules`) | **Integridad Normativa:** rechaza (`422`) texto con PII y bloquea cualquier regla que contradiga Reglas Duras (NOM-087, 0% sobrecupo, ISO 39001). |
| **Gate 3** | Motor VRP (`/optimize-routes`) | **Factibilidad y Seguridad Vial:** cálculo determinista con OR-Tools + validación bloqueante `100%` NOM-087/LFT. |
| **Gate 4** | Aprobación HITL (`/approve`) | **Supervisión Humana:** requiere aprobación explícita del planeador y cero alertas NOM-087 antes de marcar el escenario como `APROBADO`. |
| **Gate 5** | Exportación / Publicación TaaS | **Bloqueo de Liberación:** devuelve `409` si se intenta exportar o publicar un escenario no `APROBADO` o con alertas activas. |

---

## 8. Integraciones Externas y Resiliencia

| Adaptador | Proveedores soportados | Mecanismo de resiliencia |
| :--- | :--- | :--- |
| `AdaptadorCartografia` (`cartografia.py`) | OSRM (`URL_MOTOR_OSRM`) y Google Routes API (`URL_GOOGLE_ROUTES`) | *Circuit-breaker* de 30 segundos ante fallos de red/timeout con respaldo vial determinista local (distancia Haversine ajustada por factor de tortuosidad y tráfico en hora pico). |
| `AdaptadorCopilotoLlm` (`copiloto_llm.py`) | OpenAI (`CLAVE_API_OPENAI`) y Google Gemini (`CLAVE_API_GEMINI`) con política cero retención | En modo `PROVEEDOR_LLM=hibrido` o `local`, opera automáticamente con respaldo determinista local si no hay clave configurada o el proveedor externo no responde. |
| `AdaptadorGeocodificacion` (`geocodificacion.py`) | Nominatim (OpenStreetMap) | Respaldo con catálogo local de colonias (`catalogo_colonias.py`) y filtro de logs en `httpx` para evitar registrar direcciones consultadas. |

---

## 9. Topología de Despliegue y Verificación

### 9.1 Stack Completo con Docker Compose (`docker-compose.yml`)

| Servicio / Contenedor | Imagen / Construcción | Puerto | Detalles clave |
| :--- | :--- | :---: | :--- |
| `postgres_postgis` (`traxcopilot_postgis`) | `postgis/postgis:16-3.4` | `5432` | Volumen `datos_postgis`, inicialización `db/init.sql` y `healthcheck` con `pg_isready`. |
| `backend` (`traxcopilot_backend`) | `backend/Dockerfile` (`python:3.13-slim`) | `8000` | Instala `libgomp1`, usuario sin privilegios (`traxcopilot`), `PORT` dinámico, `--proxy-headers` y `healthcheck` sobre `/api/v1/health`. |
| `frontend` (`traxcopilot_frontend`) | `frontend/Dockerfile` (`node:22-alpine` -> `nginxinc/nginx-unprivileged:1.27-alpine`) | `8080` | Compila con `npm run build` (incluye ESLint), sirve SPA con `frontend/nginx.conf` (gzip, `no-cache` en `index.html` y proxy inverso `/api/` -> `http://backend:8000`). |

### 9.2 Despliegue en Nube y Desarrollo Local

- **Backend en nube (`backend/Dockerfile`):** compatible con Render, Cloud Run y Railway mediante variable dinámica `PORT`, cabeceras `X-Forwarded-*` para proxies TLS y normalización automática de `URL_BASE_DATOS` a `postgresql+psycopg://`.
- **Frontend en Vercel (`frontend/vercel.json`):** compilación con Vite (`npm run build`), reescritura SPA hacia `/index.html`, caché inmutable en `/assets/*` y cabeceras de seguridad (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- **Desarrollo local por servicios:**
  - Base de datos: `docker compose up -d postgres_postgis` (`5432`).
  - Backend: `uvicorn aplicacion.servidor:aplicacion --reload --port 8000` (`8000`) o modo demo sin PostgreSQL con `python ejecutar_demo_memoria.py`.
  - Frontend: `npm run dev` (`5173`, con proxy `/api` en `frontend/vite.config.js` apuntando a `VITE_PROXY_API`, por defecto `http://localhost:8000`).

### 9.3 Controles de Calidad Automatizados

- **Backend:** `ruff check .` (PEP 8 y complejidad ciclomática `< 10`) y suite `pytest` (flujo E2E, sincronización de `db/init.sql` con ORM/semillas, SLA `< 15 s` para 300 pasajeros y pruebas del Agente Copiloto + Caso Traxión).
- **Frontend:** `npm run format:check` (Prettier), `npm run lint` (ESLint 9 + `react`, `react-hooks`, `jsx-a11y`, complejidad `< 10`) y `npm run build` (ejecuta `lint` antes de compilar con Vite).
