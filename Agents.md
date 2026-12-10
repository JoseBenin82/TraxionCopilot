# Instrucciones Cerradas para Implementación — Frontend (React JS) y Backend (Python)

## 0. Alcance y Jerarquía de Prioridades

Aplica a todo desarrollo **Frontend en React con JavaScript (ES2022+ / JSX)** y **Backend en Python (3.11+)**.

Orden de prioridad:

1. Seguridad y protección de datos
2. Correctitud funcional según criterios de aceptación
3. Mantenibilidad y legibilidad
4. Rendimiento (Core Web Vitals en frontend; latencia y eficiencia algorítmica en backend)
5. Estilo

En caso de conflicto, prevalece la regla de mayor prioridad.

## 1. Principios Fundamentales (Definiciones Obligatorias)

* Clean Code: código legible, simple y mantenible sin depender de comentarios.
* DRY: no duplicar lógica, componentes, clases ni reglas de negocio.
* KISS: elegir la solución más simple viable.
* YAGNI: no implementar capacidades, props, clases ni abstracciones no requeridas.
* Responsabilidad Única (SRP): cada componente, hook, clase o método cumple un propósito verificable.
* Trazabilidad: requisito -> diseño -> código.
* Deuda técnica: obligación futura derivada de decisión subóptima; debe registrarse como `DEBT-<id>`.

## 2. Anti-Alucinación

* No asumir requisitos no explícitos.
* No inventar APIs, contratos, campos, endpoints, props ni estructuras de datos.
* No inventar convenciones del proyecto fuera de lo definido.
* No introducir dependencias (`npm` o `pip`) sin justificación funcional verificable.
* Si falta información crítica, detenerse y solicitar lo mínimo necesario.

Información crítica mínima:

* Contratos de entrada y salida (props, payloads de API, esquemas).
* Criterios de aceptación.
* Restricciones de seguridad y datos sensibles.
* Versiones de runtime, frameworks y dependencias permitidas.

## 3. Idioma, Validación y Contratos

* **Todo identificador propio del proyecto (variables, funciones, métodos, clases, componentes, props, constantes, archivos y carpetas) debe estar en español.** Prohibido nombrar identificadores en inglés.
  * *Únicas excepciones obligatorias:* palabras reservadas de JavaScript/React/Python (`const`, `return`, `class`, `def`, `self`, `useState`, `useEffect`), el prefijo `use` requerido por React para Custom Hooks (ej. `useOptimizacionRutas`) y nombres de propiedades externas exigidas por APIs o librerías de terceros.
  * Evitar acentos y la letra `ñ` en identificadores para prevenir problemas de codificación (ej. `tamanoBytes`, `tamano_bytes`, `anio`).
* **En Frontend (JavaScript):**
  * Usar ES Modules (`import`/`export`) y sintaxis moderna (ES2022+).
  * Garantizar contratos mediante validación en tiempo de ejecución con `zod` y JSDoc para contratos complejos.
  * Prohibido usar `var`; usar `const` por defecto y `let` solo cuando sea estrictamente necesario.
* **En Backend (Python):**
  * Uso obligatorio de **Type Hints** en todos los parámetros, atributos y valores de retorno.
  * Validar entradas y salidas de APIs y dominios mediante esquemas estrictos (ej. `Pydantic`).
  * Prohibido silenciar excepciones con bloques `except:` vacíos o genéricos sin manejo explícito.

### 3.1 Texto visible al usuario

* Todo el texto mostrado al usuario (UI, etiquetas, botones, mensajes de error, notificaciones y formatos de fecha/moneda) debe estar redactado **únicamente en español** (`es-MX` / `es`).
* No implementar capas de internacionalización (i18n) ni archivos multi-idioma (aplicar KISS y YAGNI).
* Se permite centralizar textos largos o reutilizables en archivos de constantes en español cuando ayude a evitar duplicación (DRY).

## 4. Reglas de Diseño y Estructura

### 4.1 Frontend — React con JavaScript

* Usar únicamente **Componentes Funcionales** (prohibidos los Class Components).
* Una sola responsabilidad por componente: separar la lógica de negocio/fetching en **Custom Hooks** (`use*`) y mantener los componentes enfocados en presentación.
* Máximo 2 niveles de anidación lógica; preferir *guard clauses* y *early returns*.
* Preferir composición (`children`, slots) sobre herencia o props excesivamente complejas.
* Respetar estrictamente las **Reglas de los Hooks** y la inmutabilidad del estado.
* Todo `useEffect` debe declarar su arreglo de dependencias completo y limpiar efectos secundarios (`AbortController`, timers, listeners).
* Usar `useMemo` y `useCallback` solo cuando exista un problema de rendimiento medible o estabilidad referencial requerida.

### 4.2 Backend — Python (POO y Clean Code)

* **Buen uso de Programación Orientada a Objetos (POO):**
  * Diseñar el dominio con clases cohesivas aplicando principios **SOLID** (especialmente Responsabilidad Única e Inversión de Dependencias).
  * Aplicar **encapsulación** adecuada: exponer únicamente la interfaz pública necesaria y usar prefijo `_` para métodos o atributos internos.
  * Preferir **composición e inyección de dependencias** sobre herencia profunda (evitar jerarquías de herencia de más de 2 niveles).
  * Separar responsabilidades en capas claras: entidades/modelos de dominio, servicios de negocio, repositorios/adaptadores externos y controladores/rutas API.
  * Usar `dataclasses` o modelos `Pydantic` para objetos de transferencia de datos (DTOs) y entidades estructuradas.
* **Prohibición de anidación de funciones:**
  * **Prohibido definir funciones dentro de otras funciones** (no *nested functions* ni *closures* innecesarios). Toda lógica auxiliar debe extraerse como método privado de la clase (`_metodo_auxiliar`) o función de módulo bien nombrada.
  * *Única excepción controlada:* decoradores estrictamente justificados por el framework.
* **Clean Code en Python:**
  * Métodos y funciones cortos, enfocados en una sola tarea y con máximo 2 niveles de anidación de control (`if`/`for`).
  * Usar *guard clauses* y retornos tempranos para evitar bloques `if/else` profundos.
  * Prohibido usar argumentos mutables por defecto (ej. `def procesar(elementos=[]):`).
  * No ocultar efectos colaterales: un método que consulta datos no debe modificar estado.

## 5. Nombres y Legibilidad (En Español)

* Los nombres deben expresar intención clara en español (sin mezclar inglés).
* **Convenciones Frontend (React/JS):**
  * Componentes y archivos JSX: `PascalCase` (ej. `MapaRutas.jsx`, `TarjetaIndicador.jsx`).
  * Custom Hooks: `camelCase` con prefijo `use` + nombre en español (ej. `useOptimizacionRutas.js`).
  * Utilidades y servicios: `camelCase` (ej. `formatearMoneda.js`, `servicioRutas.js`).
  * Manejadores de eventos: prefijo `manejar` interno (`manejarEnvio`) y `al` en props (`alEnviar`).
* **Convenciones Backend (Python — PEP 8 en español):**
  * Clases: `PascalCase` (ej. `OptimizadorRutas`, `ValidadorNom087`).
  * Métodos, funciones, variables y módulos: `snake_case` (ej. `calcular_distancia_metros`, `servicio_rutas.py`).
  * Métodos/atributos internos: prefijo `_` (ej. `_validar_capacidad_unidad`).
* **Convenciones Compartidas:**
  * Constantes inmutables: `UPPER_SNAKE_CASE` (ej. `RADIO_MAXIMO_CAMINATA_METROS`).
  * Booleanos como predicados en español (`es`, `tiene`, `puede`, `debe`, ej. `esValido` / `es_valido`, `tieneAlerta` / `tiene_alerta`).
  * Colecciones en plural (`rutas`, `pasajeros`, `paradas`).
  * Unidades explícitas en español (`tiempoEsperaMs` / `tiempo_espera_ms`, `radioMetros` / `radio_metros`).
  * Código entendible sin comentarios decorativos.

## 6. Comentarios Permitidos

Prohibidos comentarios redundantes o decorativos.

Permitidos únicamente:

* `TODO`
* `BUG`
* `HACK`
* `DEBT-<id>`

No se permiten emojis en código ni comentarios.

## 7. Seguridad (Frontend y Backend)

* Validar y sanitizar toda entrada externa (formularios, query params, payloads y URLs) con `zod` en frontend y `Pydantic` en backend.
* Toda URL externa debe permitir únicamente protocolos `https:` o `http:` explícitamente autorizados; bloquear `javascript:`, `data:`, `vbscript:` y credenciales embebidas.
* **Frontend:** Prohibido `dangerouslySetInnerHTML`, `eval` o `new Function`. Todo enlace externo (`<a>`) debe incluir `rel="noopener noreferrer"` y `target="_blank"`. Evitar *mixed content*.
* **Backend:** Prohibido `eval`, `exec` o deserialización insegura (`pickle`) con datos no confiables. Usar siempre consultas parametrizadas (prohibida la concatenación SQL).
* Principio de mínimo privilegio y control de acceso por rol (RBAC).
* No exponer secretos, claves privadas ni trazas internas (*stack traces*) al usuario final.
* No registrar en logs (`console.log` / `logging`) credenciales, tokens sensibles ni datos personales identificables (PII).

## 8. Configuración y Variables

### 8.1 Prohibición de Hardcoding

Prohibido hardcodear:

* URLs y Endpoints de API
* Puertos
* Credenciales, tokens o API keys
* Timeouts, límites y flags configurables

Todo valor variable debe provenir de:

* Variables de entorno (`import.meta.env.VITE_*` en frontend; `os.environ` / `pydantic-settings` en backend).
* Módulo centralizado de configuración que valide las variables al iniciar la aplicación.

### 8.2 Variables

* Autoexplicativas, en español y con unidades explícitas cuando aplique.
* Si falta una variable de entorno obligatoria -> la aplicación debe fallar explícitamente al iniciar (*fail-fast*).

## 9. Dependencias y Vulnerabilidades

* No agregar dependencias innecesarias.
* Preferir librerías estándar del lenguaje/navegador (`fetch`, `Intl`, `pathlib`, `dataclasses`, `typing`).
* Prohibido introducir dependencias con vulnerabilidades altas o críticas conocidas (`npm audit` / `pip-audit`).
* Si existe vulnerabilidad: actualizar, parchear, sustituir o detenerse y solicitar aprobación explícita.
* No copiar código externo sin validar licencia y origen.

## 10. Calidad Medible y Rendimiento

* Complejidad ciclomática < 10 por función/método/componente.
* Complejidad cognitiva < 15 por unidad.
* Sin duplicación de lógica y bajo acoplamiento.
* **Rendimiento Frontend:** `key` estables y únicas en listas (prohibido índice del array en listas dinámicas); aplicar *code splitting* (`React.lazy` + `Suspense`) en módulos pesados.
* **Rendimiento Backend:** evitar consultas N+1, operaciones bloqueantes innecesarias en rutas asíncronas y cargas completas en memoria cuando se pueda iterar por lotes.

## 11. Linting y Formato

* **Frontend:** **ESLint** (`eslint-plugin-react`, `eslint-plugin-react-hooks`, `eslint-plugin-jsx-a11y`) + **Prettier**.
* **Backend:** **Ruff** (linter + formateador compatible con PEP 8 / Black) configurado obligatoriamente.
* El comando de `build` / CI debe fallar si el linter reporta errores.

## 12. Uso Responsable de IA

* El agente es responsable final del resultado.
* No integrar código no comprendido.
* No usar datos sensibles (PII, credenciales) en prompts.
* Validar y probar toda salida generada.

## 13. Variables de Entorno Requeridas

Ver `.env.example` para la configuración. Las variables de frontend se inyectan en *build time* (ej. prefijo `VITE_`) y nunca deben incluir secretos privados del servidor.

## 14. Comportamiento ante Información Insuficiente

Si falta información crítica:

* Detenerse.
* Solicitar contrato I/O mínimo (props/API/esquemas).
* Solicitar criterios de aceptación.
* Solicitar restricciones de seguridad.
* No asumir.