# TraxCopilot — Estandarizador Inteligente de Rutas

MVP funcional End-to-End desarrollado para estandarizar el diseño, validación, supervisión y publicación de rutas de transporte de personal, corporativo, escolar y social (**LIPU by TRAXION**). Combina un motor matemático y geoespacial 100% determinista con un Copiloto de IA explicable y un Agente Conversacional bajo supervisión humana (*Human-in-the-Loop*), sin exponer datos personales (PII) al modelo de lenguaje.

## Demo en vivo

**Aplicación desplegada para revisión:** https://trax-copilot.vercel.app/

| Capa | Servicio | Detalle |
| :--- | :--- | :--- |
| Frontend | Vercel | SPA React + Vite (`frontend/`, configuración en `frontend/vercel.json`). |
| Backend | Render | API FastAPI en contenedor Docker (`backend/Dockerfile`), salud en `/api/v1/health`. |
| Base de datos | Neon | PostgreSQL + PostGIS gestionado (región `us-east-1`), conexión `pooled` con TLS. |

- El frontend consume la API vía `VITE_URL_BASE_API` y el backend acepta únicamente el origen de Vercel mediante `ORIGENES_CORS`.
- La demo usa autenticación simulada (`HABILITAR_AUTH_DEMO`): el selector **Rol** del encabezado cambia el perfil y, con él, las etapas, pestañas y herramientas visibles (ver `DEBT-MVP-01`).
- Si el backend está en un plan gratuito de Render, puede suspenderse por inactividad; la primera petición tras una pausa puede tardar entre 30 y 60 segundos. Abre `/api/v1/health` antes de una presentación en vivo (ver `DEBT-MVP-11`).

## Problema

En la operación diaria de movilidad de personas (más de 400 clientes y 8,516 unidades en cinco regiones), no existe un criterio único y estandarizado para diseñar rutas. Cada planeador o región define de forma manual radios de caminata, ocupación mínima, márgenes de llegada y asignación de flota, a menudo a partir de padrones de pasajeros con registros incompletos o sin validar.

Esto genera cuatro problemas críticos:

- **Falta de estandarización operativa:** criterios dispares por región y dependencia del juicio manual para detectar desviaciones en rutas existentes.
- **Baja adopción de rutas optimizadas:** el sistema previo de optimización registra apenas 32.9% de adopción real (frente a la meta de `>= 70%`), debido a que los planeadores no reciben explicaciones claras de los cambios ni pueden incorporar restricciones locales de forma controlada.
- **Kilómetros improductivos y sobrecosto:** asignación subóptima de patios y baja ocupación de autobuses que incrementan kilómetros en vacío (*deadhead*), consumo de combustible y mantenimiento.
- **Riesgos normativos y de seguridad vial:** validaciones de fatiga y descansos (NOM-087-SCT-2-2017 / LFT) y zonas de riesgo (ISO 39001) que no se aplican de forma bloqueante desde la planeación.

## Para quién

TraxCopilot está diseñado para los distintos actores que intervienen en el ciclo de vida de una ruta:

- **Planeador de rutas:** carga demanda, resuelve registros incompletos con el agente conversacional, audita rutas actuales, agrega reglas locales, optimiza, ajusta paradas en el mapa y aprueba o rechaza propuestas.
- **Supervisor de operaciones / Torre de control:** autoriza excepciones controladas en reglas blandas (ámbar), monitorea KPIs de adopción y libera la publicación hacia el ecosistema operativo.
- **Equipo comercial y sostenibilidad (CSO):** consulta ahorros financieros (marginales y totales), reducción de emisiones bajo GHG Protocol y rutas candidatas a electrificación.
- **Administrador TaaS y gobernanza:** gestiona el catálogo versionado de plantillas corporativas, control de acceso por roles (RBAC) y trazabilidad en la bitácora auditable.
- **Fundación TRAXIÓN:** planea rutas sociales bajo la plantilla *Movilidad con Causa* maximizando beneficiarios dentro de un presupuesto donado.
- **Sistemas externos TaaS:** consumen manifiestos, geocercas y resúmenes de flota aprobados vía API REST (*ETA App*, *Schools App*, *Bustracker* y *SIGI*).

## Cómo funciona

La aplicación organiza la operación en dos vistas principales sincronizadas en la URL (**Trax Router** y **Monitor**), acompañadas de un **Agente Copiloto** flotante disponible en todo momento dentro del flujo de planeación:

1. **Demanda y privacidad ARCO (Etapa 1):** Se crea un escenario (o se carga con un clic el escenario demo de Puebla con 300 pasajeros) y se sube el padrón en CSV/Excel. El sistema descarta automáticamente columnas con PII, genera un `token_pasajero` anónimo, proyecta cada origen a un nodo vial y aísla filas inválidas o incompletas en un reporte descargable conservando turno y colonia de referencia.
2. **Plantilla de estándares (Etapa 2):** Se selecciona una plantilla corporativa versionada (*Planta Industrial*, *Corporativo*, *Escolar* o *Movilidad con Causa*) con reglas duras bloqueadas (NOM-087, 0% sobrecupo, polígonos ISO 39001) y reglas blandas editables. Si se solicita flexibilizar un umbral fuera de rango, el sistema solicita aprobación de `SUPERVISOR`.
3. **Auditoría de rutas actuales (Etapa 3):** De forma opcional se evalúan rutas diseñadas manualmente para obtener un *Score de Estandarización (0-100)*, KPIs agrupados por categoría y hallazgos georreferenciados en el mapa.
4. **Copiloto de reglas locales (Etapa 4):** El planeador redacta restricciones en español y el endpoint `/parse-rules` (sin PII) las traduce a JSON validado. Si la instrucción contiene datos personales o contradice una regla dura, se bloquea automáticamente antes de confirmarse.
5. **Enrutamiento determinista (Etapa 5):** El motor matemático (`scikit-learn`, `Google OR-Tools` y `OSRM` / `Google Routes` con *circuit-breaker* y respaldo vial local) agrupa paradas (`<= 600 m`), asigna vans o autobuses desde el patio más cercano, valida NOM-087/LFT de forma bloqueante y etiqueta rutas candidatas a unidad eléctrica (`< 120 km/día`). En *Movilidad con Causa* cambia el objetivo a maximizar beneficiarios dentro del presupuesto disponible.
6. **Aprobación humana y ajuste en mapa (Etapa 6):** El copiloto redacta explicaciones en español (`/explain-route`) por ruta. El planeador compara *Antes vs. Después*, puede arrastrar paradas en el mapa con revalidación en tiempo real y aprueba o rechaza indicando un motivo estructurado. Ningún escenario se aprueba con alertas NOM-087 activas.
7. **Tablero de impacto (Etapa 7):** Genera el *Balanced Scorecard* con bloques de Operación, Finanzas, Personas, Planeta (GHG Protocol) e Impacto Social, con descarga de reporte ejecutivo.
8. **Exportación y publicación TaaS (Etapa 8):** Con el escenario en estado `APROBADO` y bajo permisos RBAC, habilita la descarga de manifiestos (`CSV`/`JSON`), trazos y geocercas (`GeoJSON`), resumen de flota y publicación hacia plataformas operativas.
9. **Agente Copiloto conversacional (widget flotante):** Opera bajo la regla *"el código decide; el agente solo conversa"*. Guía un cuestionario de 6 datos del servicio, clasifica intenciones localmente en 4 capas (reglas + TF-IDF + MLP), resuelve registros sin coordenadas (dirección vía Nominatim sin registrar PII en logs, centroide de colonia con bandera de riesgo o exclusión), evalúa reglas con semáforo (`VERDE` / `AMARILLO` / `ROJO`), consulta costos y KPIs directamente del motor y permite ejecutar el escenario reproducible **Caso Traxión (Chalco -> Cuautitlán Izcalli, 52 colaboradores)**.
10. **Monitor de gobernanza (pestaña Monitor):** Centraliza KPIs globales del servicio agrupados por categoría y la bitácora auditable con hashes SHA-256, filtro por escenario activo, ordenamiento por fecha y paginación.



### Agente Copiloto conversacional y Caso Traxión

- **Módulo de agente en backend (`backend/aplicacion/servicios/agente_copiloto/`):** máquina de estados por escenario, detección de registros incompletos, cuestionario de 6 datos obligatorios, clasificador local de intenciones en 4 capas (reglas, TF-IDF + MLP, umbral de confianza `0.6` y solicitud de aclaración) y semáforo normativo (`ROJO` regla dura, `AMARILLO` regla blanda, `VERDE` cumplimiento).
- **Resolución de registros sin coordenadas:** integración con `AdaptadorGeocodificacion` (Nominatim con filtro de logs para no registrar direcciones), respaldo con catálogo local de colonias marcando bandera de riesgo y opción de exclusión para atención del coordinador.
- **Nuevos endpoints REST:** `POST /api/v1/scenarios/{scenario_id}/agent/chat` (conversación guiada y consulta de costos/KPIs leídos directamente del tablero de impacto sin inventar cifras) y `POST /api/v1/demo/caso-traxion` (escenario reproducible Chalco -> Cuautitlán Izcalli con 52 colaboradores).
- **Widget flotante en frontend (`WidgetChatCopiloto.jsx` y `PanelChatCopiloto.jsx`):** botón flotante colapsable en la esquina inferior derecha de *Trax Router* que conserva la conversación abierta o cerrada, muestra avatares de agente/usuario, botones de acción rápida y semáforo visual.
- **Arranque ligero en memoria (`backend/ejecutar_demo_memoria.py`):** permite ejecutar la API completa sin PostgreSQL para demostraciones y pruebas rápidas locales.

### Rediseño de interfaz y mejoras en Frontend

- **Arquitectura de dos pestañas persistentes (`TabTemplate` + `Zustand`):** separación del panel en **Trax Router** y **Monitor**, sincronizando la pestaña activa con el hash de la URL para conservar la vista al recargar.
- **Nueva identidad visual y componentes atómicos:** migración del color de marca a verde vibrante (encabezado, botones primarios, pestañas, foco y progreso), incorporación de iconos SVG Feather (`Icono.jsx`), cargadores (`Cargador.jsx` con `react-spinners`), esqueletos de carga (`Esqueletos.jsx` con `react-content-loader`) y pulso animado en el indicador de salud de la API.
- **Barra de etapas compacta y trazabilidad visual:** etapas numeradas del 1 al 8 con expansión interactiva, indicador de etapas completadas y títulos simplificados sin códigos internos visibles.
- **Monitor y auditoría mejorados:** KPIs agrupados y diferenciados por categoría (`GruposKpi.jsx`) tanto en *Monitor* como en *Auditoría As-Is*, lista de hallazgos con scroll sincronizado a la altura del mapa, y bitácora global (hasta 200 registros) con casilla explícita de filtro por escenario activo, ordenamiento por fecha y paginación (`Paginador.jsx` + `usePaginacion.js`).
- **Resiliencia en cliente:** componente `LimiteErrores.jsx` con recuperación automática ante *chunks* obsoletos tras despliegues y proxy `/api` configurado en `vite.config.js` para desarrollo local sin conflictos de CORS.

### Contenerización, despliegue y documentación

- **Docker Compose completo (`docker-compose.yml`):** orquestación integrada de los tres servicios (`postgres_postgis`, `backend` y `frontend`) con *healthchecks* y red interna.
- **Imágenes listas para la nube:** `backend/Dockerfile` respetando la variable dinámica `PORT`, cabeceras `X-Forwarded-*` para proxies TLS (Render, Cloud Run, Railway) y normalización automática de `URL_BASE_DATOS` a `psycopg`; `frontend/Dockerfile` multi-etapa con Nginx sin privilegios y sin caché en `index.html`.
- **Despliegue de frontend en Vercel (`frontend/vercel.json`):** reescritura SPA, caché inmutable para `/assets/*` y cabeceras de seguridad (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- **Documentación y cobertura de pruebas:** publicación de [docs/arquitectura.md](docs/arquitectura.md) (arquitectura implementada con diagramas Mermaid) y [docs/bitacora_ia_agente_copiloto.md](docs/bitacora_ia_agente_copiloto.md), junto con la ampliación de la suite `pytest` en `backend/pruebas/` (flujo E2E, SLA `< 15 s`, sincronización `db/init.sql`/ORM, agente conversacional y Caso Traxión).

## Estado actual del proyecto

- **Base de datos (`db/` + `docker-compose.yml`):** PostgreSQL 16 + PostGIS 3.4 en Docker con inicialización idempotente (`db/init.sql`), 11 tablas operativas con índices espaciales GIST y 4 plantillas semilla (`TPL-IND-01`, `TPL-CORP-01`, `TPL-ESC-01`, `TPL-CAUSA-01`). En la demo desplegada se usa Neon y el esquema lo crea el backend al arrancar.
- **Backend (`backend/`):** API REST en FastAPI (`/api/v1`) con 10 routers, autenticación JWT HS256 (6 roles RBAC), motor VRP determinista (`OR-Tools` + `scikit-learn`), validador bloqueante NOM-087/LFT/ISO 39001, adaptador cartográfico híbrido, copiloto IA híbrido (OpenAI / Gemini / respaldo determinista local) y módulo de Agente Copiloto conversacional. Verificado con `Ruff` y suite `pytest`.
- **Frontend (`frontend/`):** SPA en React 19 + Vite 8 + Leaflet + Zustand + Zod v4 dividida en las vistas **Trax Router** (8 etapas + mapa interactivo + widget de Agente Copiloto) y **Monitor** (KPIs agrupados + bitácora paginada). Las etapas, pestañas y el widget del agente cambian según el rol seleccionado (`frontend/src/constantes/permisosRol.js`, alineado con el RBAC del backend). Verificado con `ESLint`, `Prettier` y `vite build`.

## Deudas técnicas conocidas del MVP

A continuación se listan las obligaciones técnicas vigentes en el código y en el despliegue actual (incluyendo las ya marcadas con `DEBT-*` en el repositorio) que deberán atenderse antes de operar en producción. La severidad indica el riesgo para producción: **Alta** bloquea o expone la operación, **Media** degrada calidad o mantenibilidad, **Baja** es higiene de código.

| ID | Severidad | Área | Ubicación | Descripción e impacto |
| :--- | :--- | :--- | :--- | :--- |
| `DEBT-MVP-01` | Alta | Seguridad / Auth | `backend/aplicacion/rutas/autenticacion.py`, `frontend/src/componentes/EncabezadoOperativo.jsx`, `frontend/src/constantes/permisosRol.js` | Emisión de JWT en modo demo (`POST /api/v1/auth/token` y selector de rol en UI) sin verificación de credenciales, SSO/OIDC, tabla de usuarios ni rotación de *refresh tokens*. La visibilidad por rol en el frontend es solo un filtro de interfaz; el control real está en el backend, pero cualquier visitante puede elegir cualquier rol mientras el modo demo esté activo. |
| `DEBT-AG-03` | Alta | Agente Copiloto | `backend/aplicacion/servicios/agente_copiloto/sesion_agente.py` | `AlmacenSesionesAgente` guarda el estado conversacional en memoria del proceso. Se pierde al reiniciar el contenedor, al reactivarse tras una suspensión por inactividad en Render y no escala con varias réplicas. |
| `DEBT-MVP-02` | Alta | Integración TaaS | `backend/aplicacion/servicios/servicio_impacto_exportacion.py` | `POST /scenarios/{scenario_id}/publish-taas` valida el Gate 5 y genera referencias internas de despacho, pero aún no envía payloads reales a las APIs/colas de *ETA App*, *Schools App*, *Bustracker* y *SIGI*. |
| `DEBT-MVP-03` | Alta | Base de datos | `backend/aplicacion/repositorios/repositorio_postgis.py`, `db/init.sql` | El esquema se crea con `create_all()` al arrancar (en Docker Compose además con `init.sql`; en Neon solo con `create_all()`), sin migraciones incrementales versionadas (por ejemplo Alembic). Evolucionar tablas en producción exige recrear la base o aplicar SQL a mano. |
| `DEBT-MVP-06` | Media | Calidad y CI/CD | `frontend/package.json`, raíz del repositorio | El frontend carece de pruebas automatizadas (Vitest / Testing Library). El único workflow existente notifica clones del repositorio; no hay pipeline que valide `ruff`, `pytest`, `eslint`, `prettier`, `vite build` ni auditorías de vulnerabilidades en cada PR. |
| `DEBT-MVP-05` | Media | Cartografía / Tiempos | `backend/aplicacion/configuracion.py`, `backend/aplicacion/adaptadores/cartografia.py` | El cálculo de tiempo a bordo en corredores interurbanos largos (como Chalco -> Cuautitlán Izcalli) usa una velocidad urbana base fija cuando OSRM no responde; requiere perfiles diferenciados (urbano vs. carretera) y conexión productiva a OSRM o Google Routes API. |
| `DEBT-AG-05` | Media | Agente / Solver VRP | `backend/aplicacion/servicios/agente_copiloto/servicio_caso_traxion.py` | La prioridad operativa capturada en el chat se registra en sesión, pero el motor de optimización todavía no la pondera dentro de su función objetivo. |
| `DEBT-AG-04` | Media | Geocodificación | `backend/aplicacion/servicios/agente_copiloto/catalogo_colonias.py` | El catálogo local de respaldo cubre únicamente colonias derivadas del Caso Traxión Chalco; debe reemplazarse por un catálogo geográfico oficial (INEGI / SEPOMEX). |
| `DEBT-MVP-11` | Media | Despliegue / Disponibilidad | Servicio en Render | En un plan gratuito, el servicio se suspende por inactividad y tiene memoria limitada. No se ha medido el consumo de memoria del solver (`OR-Tools`, `scikit-learn`) bajo carga en el entorno desplegado. |
| `DEBT-MVP-09` | Media | Despliegue / Infraestructura | Paneles de Vercel, Render y Neon | La configuración (variables de entorno, `ORIGENES_CORS`, secretos, región) se hizo a mano en los paneles de cada proveedor. No existe infraestructura como código (por ejemplo `render.yaml`) para reproducir el despliegue. |
| `DEBT-MVP-10` | Media | Despliegue / Entornos | Proyecto Neon, servicio en Render | Hay un único entorno (una base Neon y un backend) compartido por demo y pruebas, sin *staging*. Neon permite ramas de base de datos que aún no se utilizan para aislar pruebas. |
| `DEBT-MVP-12` | Media | Despliegue / Observabilidad | Render, Neon | No hay logs estructurados centralizados, alertas ni plan de respaldo y restauración de la base documentado. |
| `DEBT-MVP-04` | Baja | Copiloto LLM | `backend/aplicacion/adaptadores/copiloto_llm.py` | El adaptador LLM no expone un método público para redacción conversacional del Agente Copiloto, por lo que `/agent/chat` responde siempre con plantillas deterministas (`llm_used: false`). |
| `DEBT-MVP-07` | Baja | Dependencias Frontend | `frontend/package.json` | La dependencia `epic-spinners` permanece declarada en `dependencies` sin uso en `frontend/src/` (los cargadores activos usan `react-spinners` y `react-content-loader`). |
| `DEBT-MVP-08` | Baja | Nomenclatura interna | `backend/aplicacion/servicios/servicio_impacto_exportacion.py`, `frontend/src/componentes/PanelGobernanzaTrl5.jsx`, `frontend/src/vistas/VistaGobernanzaTrl5.jsx` | Persisten referencias históricas a `CU-06` en mensajes de error del Gate 5 y en tags de rutas, y sufijos `Trl5` en nombres internos de archivos/componentes ya limpiados en la interfaz visible. |

## Qué falta aún por implementar

### Corto plazo (maduración del MVP y Agente Copiloto)

- **Persistencia de sesiones del Agente Copiloto en base de datos:** actualmente el historial conversacional vive en memoria (`AlmacenSesionesAgente`) de manera local y se pierde al reiniciar el servidor; falta persistirlo en PostgreSQL vinculado a cada escenario (`DEBT-AG-03`).
- **Uso de la prioridad del chat en el motor de optimización:** el agente registra la prioridad operativa seleccionada por el planeador, pero el solver VRP todavía no pondera esa preferencia dentro de la función objetivo (`DEBT-AG-05`).
- **Redacción opcional con LLM en el Agente Copiloto:** agregar un método público seguro en `AdaptadorCopilotoLlm` para redactar respuestas conversacionales más naturales manteniendo `0%` PII y cifras calculadas únicamente por el motor (`DEBT-MVP-04`).
- **Ampliación del catálogo de colonias y calibración de velocidades:** el catálogo local de respaldo cubre actualmente la zona de Chalco; falta extenderlo a más corredores industriales y calibrar los parámetros de velocidad/tráfico en trayectos largos (como Chalco -> Cuautitlán Izcalli) contra OSRM o Google Routes API en producción (`DEBT-AG-04`, `DEBT-MVP-05`).

### Paso a producción 

- **Autenticación corporativa federada (SSO / OIDC):** reemplazar el flujo demo de emisión de tokens (`/auth/token` y selector de roles en la interfaz) por integración con el proveedor de identidad corporativo y administración persistente de usuarios (`DEBT-MVP-01`).
- **Pruebas automatizadas en Frontend y pipeline CI/CD:** agregar pruebas unitarias y de componentes en React (por ejemplo Vitest + Testing Library) y automatizar en CI la ejecución de `ruff`, `pytest`, `eslint`, `prettier`, `vite build` y auditorías de vulnerabilidades (`npm audit` / `pip-audit`) (`DEBT-MVP-06`).
- **Conectores productivos hacia el ecosistema TaaS:** integrar la publicación de manifiestos y geocercas directamente con las APIs y colas productivas de *ETA App*, *Schools App*, *Bustracker* y *SIGI* (`DEBT-MVP-02`).

### Evolución de producto 

- **Telemetría GPS y sensores de fatiga en tiempo real:** ingesta continua de las unidades en operación para comparar ejecución real contra plan aprobado y habilitar ajustes dinámicos ante incidentes viales.
- **Integración bidireccional con ERP, nómina y facturación:** sincronización automática de costos reales por kilómetro, liquidación de operadores y facturación por contrato/cliente.
- **Extensión a otros segmentos de TRAXION:** nuevas plantillas y motores de reglas para **Movilidad de Carga** (FTL/LTL, materiales peligrosos, cruces fronterizos) y **Última Milla** (Redpack).

## Cómo ejecutarlo localmente

### Opción A: Stack completo con Docker Compose

Levanta PostgreSQL + PostGIS, Backend FastAPI y Frontend con Nginx en un solo comando:

```powershell
docker compose up -d --build
```

- Frontend (Nginx): `http://localhost:8080`
- Backend API / Swagger UI: `http://localhost:8000/docs`
- Salud del servicio: `http://localhost:8000/api/v1/health`

### Opción B: Desarrollo local por servicios

#### 1. Levantar solo PostgreSQL + PostGIS

```powershell
docker compose up -d postgres_postgis
```

#### 2. Iniciar el Backend (FastAPI)

Revisa `backend/.env` (basado en `backend/.env.example`) y ejecuta:

```powershell
cd backend
.\.venv\Scripts\activate
uvicorn aplicacion.servidor:aplicacion --reload --port 8000
```

Para pruebas rápidas o demos sin PostgreSQL (repositorio en memoria):

```powershell
cd backend
.\.venv\Scripts\activate
python ejecutar_demo_memoria.py
```

#### 3. Iniciar el Frontend (React + Vite)

Revisa `frontend/.env` (basado en `frontend/.env.example`) y ejecuta:

```powershell
cd frontend
npm run dev
```

Abre `http://localhost:5173` en tu navegador (Vite reenvía `/api` al backend local automáticamente).

## Verificación de calidad y pruebas

```powershell
# Backend
cd backend
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\pytest.exe -v

# Frontend
cd frontend
npm run format:check
npm run lint
npm run build
```

## Documentación técnica adicional

- [Arquitectura del sistema](docs/arquitectura.md)
- [Catálogo de casos de uso](docs/cat_logo_de_casos_de_uso.md)
- [Flujo End-to-End](docs/flujo_end_to_end.md)
- [Matriz de priorización y roadmap](docs/matriz_de_priorizaci_n_traxcopilot_traxion.md)
- [Bitácora de uso de IA — Agente Copiloto](docs/bitacora_ia_agente_copiloto.md)
