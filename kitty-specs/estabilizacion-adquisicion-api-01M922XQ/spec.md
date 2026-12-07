# Mission Specification: Estabilización de Adquisición y API

**Mission Branch**: `feat/vista-dash-en-vivo-flask-serial`
**Created**: 2026-12-05
**Status**: Draft
**Input**: User description: "Backend Tasks: Estabilización de Adquisición y API (Fase Pre-Pipeline/DB) — Tarea 1: Exponer métricas temporales reales (gaps y tasa)."

## Contexto y Alcance

El backend `flask_serial` recibe líneas CSI del ESP32 por UART, las parsea a
`CsiLine`, las convierte a `CsiFrame` y las acumula en una `CsiWindow` de tamaño
fijo por conteo de frames. La ventana asume implícitamente que N frames cubren
un intervalo de tiempo estable, pero el firmware reporta CSI por paquete WiFi
recibido en modo promiscuo: la cadencia no es uniforme y depende del tráfico
del entorno.

Esta misión expone métricas temporales calculadas a partir de los timestamps
reales de los frames de la ventana actual, para que el operador y las
herramientas posteriores sepan a qué tasa efectiva se está muestreando y
cuántos huecos contiene la ventana.

**Dentro del alcance**: cálculo y exposición de `rate_hz_effective`,
`dt_mean_ms`, `dt_std_ms` y `gap_count` en las estadísticas de la ventana y del
worker de adquisición, visibles a través del endpoint de estado.

**Fuera del alcance**: cualquier cambio a Hampel, Savitzky-Golay, compensación
AGC, sustracción de fondo, remuestreo temporal, pipeline de procesamiento,
base de datos, y el resto de tareas del brief original de backend.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ver la tasa real y los huecos de la ventana actual (Priority: P1)

Como operador del sistema CSI, quiero consultar el endpoint de estado y ver la
tasa efectiva de adquisición, el intervalo medio, su desviación y el número de
huecos de la ventana actual, para saber si la captura es densa o está dominada
por ráfagas y pausas.

**Why this priority**: Es el criterio de aceptación central del brief. Sin esto
no se puede interpretar ninguna ventana de 100 frames como una unidad temporal.

**Independent Test**: Se puede probar sin hardware alimentando una ventana con
una lista conocida de timestamps y consultando las estadísticas resultantes.

**Acceptance Scenarios**:

1. **Given** una ventana con 100 frames cuyos timestamps cubren 8.911 s,
   **When** se consultan las estadísticas, **Then** `rate_hz_effective` es
   `(100 - 1) / 8.911` (≈ 11.11) y no un valor constante prefijado.
2. **Given** una ventana con intervalos donde algunos `dt` superan 40 ms,
   **When** se consultan las estadísticas, **Then** `gap_count` es exactamente
   el número de intervalos con `dt > 40.0` ms.
3. **Given** una ventana que rota (entra un frame nuevo y sale el más antiguo),
   **When** se consultan las estadísticas inmediatamente después,
   **Then** los valores reflejan los frames actualmente almacenados, no un
   acumulado histórico.

---

### User Story 2 - Validar las métricas contra una captura de referencia (Priority: P2)

Como investigador, quiero verificar el cálculo con `ejemplo4.txt` y con
capturas sintéticas que reproduzcan el patrón bimodal descrito en `exp1.txt`
(ráfagas de ~180 Hz separadas por huecos de 40–75 ms), para confiar en las
métricas antes de conectar los ESP32.

**Why this priority**: El usuario no tiene hardware conectado; la validación
offline es la única evidencia disponible en esta fase.

**Independent Test**: Se ejecuta la suite de pruebas con fixtures sintéticos y
con la captura de referencia, sin abrir ningún puerto serie.

**Acceptance Scenarios**:

1. **Given** un fixture con ráfagas y huecos conocidos, **When** se calculan las
   métricas, **Then** la tasa, la media, la desviación y el conteo de huecos
   coinciden con los valores esperados calculados de forma independiente.
2. **Given** la captura `ejemplo4.txt` (100 timestamps), **When** se calculan
   las métricas, **Then** se obtiene una tasa efectiva cercana a 11.1 Hz y
   `gap_count` igual a 99, consistente con sus intervalos de ~90 ms.
3. **Given** dos fixtures, uno uniforme a ~11 Hz y otro bimodal de campo a
   ~58 Hz con huecos de 40–75 ms, **When** se calculan las métricas,
   **Then** ambos se procesan sin error y reportan tasas, desviaciones y
   `gap_count` coherentes con su escenario.

---

### User Story 3 - No romper el procesamiento existente (Priority: P3)

Como responsable del backend, quiero que añadir métricas no altere las salidas
del pipeline actual (Hampel, SavGol, AGC) ni los contratos de API existentes,
para no invalidar experimentos ni la vista en vivo ya entregada.

**Why this priority**: Es una restricción explícita del brief y protege trabajo
ya aceptado.

**Independent Test**: Se ejecutan las pruebas existentes de adquisición,
ventana, rutas y vista, y se comparan las salidas del pipeline antes y después
del cambio.

**Acceptance Scenarios**:

1. **Given** el pipeline actual, **When** se añaden las métricas, **Then** las
   matrices de salida y los parámetros de filtrado no cambian.
2. **Given** la respuesta de `/api/status`, **When** se consulta, **Then** los
   campos previos siguen presentes y los nuevos son aditivos.

---

### Edge Cases

- **Ventana vacía**: no hay frames. Las métricas deben ser valores definidos
  (`rate_hz_effective = 0.0`, `dt_mean_ms = 0.0`, `dt_std_ms = 0.0`,
  `gap_count = 0`) y la consulta no debe lanzar excepción.
- **Un solo frame**: no existe ningún `dt`. Mismo tratamiento que ventana vacía.
- **Timestamps idénticos**: `span = 0`. La tasa no se puede calcular por
  división; debe devolverse `0.0` sin lanzar `ZeroDivisionError`.
- **Timestamps no monótonos**: la ventana puede contener un `dt` negativo por
  desorden de llegada. El cálculo no debe lanzar excepción; el comportamiento
  se documenta y se prueba.
- **Intervalo exactamente 40 ms**: no cuenta como hueco (la condición es
  estricta: `dt > 40.0` ms).
- **Múltiples puertos**: cada ventana calcula sus métricas de forma
  independiente; no se mezclan timestamps entre dispositivos.
- **Worker sin ventana o detenido**: sus estadísticas deben seguir siendo
  consultables sin excepción.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Title | User Story | Priority | Status |
|----|-------|------------|----------|--------|
| FR-001 | Tasa efectiva de la ventana | Como operador, quiero `rate_hz_effective` calculada como `(n - 1) / (t_ultimo - t_primero)` sobre los frames actualmente en la ventana, para conocer la cadencia real. `n` frames definen `n - 1` intervalos; el "frames totales" del brief se interpreta como intervalos medidos. | High | Open |
| FR-002 | Intervalo medio | Como operador, quiero `dt_mean_ms` con la media aritmética de las diferencias consecutivas de timestamp en milisegundos, para caracterizar la cadencia típica. | High | Open |
| FR-003 | Desviación del intervalo | Como operador, quiero `dt_std_ms` con la desviación estándar poblacional de los `dt`, para detectar bimodalidad y dispersión. | High | Open |
| FR-004 | Conteo de huecos | Como operador, quiero `gap_count` con el número de intervalos donde `dt > 40.0` ms, para cuantificar las pausas entre ráfagas. | High | Open |
| FR-005 | Exposición en la ventana | Como consumidor del backend, quiero que los cuatro valores aparezcan en el diccionario `stats` de `CsiWindow`, para consultarlos junto con `buffered`, `ready` y las tasas de rechazo. | High | Open |
| FR-006 | Exposición en el worker | Como consumidor del backend, quiero que los mismos cuatro nombres aparezcan en el diccionario `stats` de `AcquisitionWorker`, para que el worker reporte la ventana que alimenta sin duplicar lógica de cálculo. | High | Open |
| FR-007 | Endpoint de estado | Como operador, quiero que `/api/status` incluya las métricas en `state.windows` y `state.workers`, para verlas con una sola consulta HTTP. | High | Open |
| FR-008 | Cálculo bajo demanda | Como responsable del backend, quiero que las métricas se calculen a partir de los frames almacenados en el momento de la consulta, para que rotaciones y nuevos frames se reflejen sin caché obsoleta. | Medium | Open |
| FR-009 | Casos degenerados definidos | Como responsable del backend, quiero que ventanas con menos de dos frames o con `span = 0` devuelvan métricas definidas y no excepciones, para no degradar el endpoint de estado. | Medium | Open |
| FR-010 | Independencia por puerto | Como operador multi-dispositivo, quiero que cada ventana calcule sus métricas solo con sus propios frames, para no contaminar lecturas entre puertos. | Medium | Open |

#### Definición de tasa efectiva

`rate_hz_effective = (n - 1) / (t_ultimo - t_primero)`, donde `n` es el número
de frames retenidos por la ventana. Se usa `n - 1` porque `n` frames delimitan
`n - 1` intervalos; dividir por `n` contaría un intervalo inexistente y
sobreestimaría la tasa. Esta interpretación del brief ("frames totales") queda
fijada aquí para evitar ambigüedad.

### Non-Functional Requirements

| ID | Title | Requirement | Category | Priority | Status |
|----|-------|-------------|----------|----------|--------|
| NFR-001 | Coste de consulta | Calcular las métricas para una ventana de 100 frames debe tardar menos de 5 ms en el host de desarrollo, medido en pruebas. | Performance | Medium | Open |
| NFR-002 | Consistencia concurrente | La consulta de estadísticas debe tomar una instantánea coherente bajo el lock de la ventana; no debe leer un buffer a medio rotar ni lanzar por concurrencia. | Reliability | High | Open |
| NFR-003 | Precisión numérica | Los valores deben reportarse como `float` sin redondeo artificial; la tolerancia de comparación en pruebas es `1e-6` para tasa, media y desviación, y exactitud entera para `gap_count`. | Correctness | High | Open |
| NFR-004 | Validación sin hardware | La funcionalidad debe poder validarse por completo con fixtures sintéticos y `ejemplo4.txt`, sin conectar ESP32 ni abrir puertos serie. | Testability | High | Open |
| NFR-005 | Memoria acotada | El cálculo no debe introducir buffers acumulativos ilimitados; debe usar como máximo los frames ya retenidos por la ventana. | Performance | Medium | Open |

### Constraints

| ID | Title | Constraint | Category | Priority | Status |
|----|-------|------------|----------|----------|--------|
| C-001 | Pipeline intacto | No se modifica la lógica de Hampel, Savitzky-Golay, compensación AGC, sustracción de fondo ni los parámetros de filtrado. | Technical | High | Open |
| C-002 | Timestamps del dispositivo | Los timestamps de `CsiFrame` pueden ser uptime del ESP32 (p. ej. 447–450 s), no epoch Unix. Las métricas usan solo diferencias entre timestamps de la misma ventana, nunca el reloj del host. | Technical | High | Open |
| C-003 | Compatibilidad de API | Los campos nuevos en `/api/status` son aditivos; no se eliminan ni renombran campos existentes. | Technical | High | Open |
| C-004 | Sin dependencias nuevas | El cálculo usa solo la biblioteca estándar de Python (`statistics`/`math`) o NumPy ya presente; no se añaden paquetes. | Technical | Medium | Open |
| C-005 | Alcance acotado | Esta misión cubre únicamente la Tarea 1 del brief. Otras tareas de backend requieren su propia especificación. | Business | High | Open |

### Key Entities *(include if data)*

- **Métricas temporales de ventana**: `rate_hz_effective` (Hz), `dt_mean_ms`
  (ms), `dt_std_ms` (ms), `gap_count` (entero). Se derivan de los timestamps de
  los frames retenidos; no se persisten.
- **Ventana CSI (`CsiWindow`)**: buffer circular por puerto con tamaño fijo y
  lock propio; fuente de las métricas.
- **Worker de adquisición (`AcquisitionWorker`)**: hilo que lee, parsea y
  alimenta una ventana; reporta las métricas de esa ventana junto a sus
  contadores de ingesta.
- **Captura de referencia `ejemplo4.txt`**: archivo JSON en la raíz del repo
  con 100 frames (`timestamps`, `amplitudes`, etc.) usado como caso real de
  validación offline.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Para cualquier ventana con al menos dos frames y `span > 0`,
  `rate_hz_effective` coincide con `(n - 1) / (t_ultimo - t_primero)` dentro de
  `1e-6`.
- **SC-002**: `gap_count` coincide exactamente con el número de `dt > 40.0` ms
  en fixtures con huecos conocidos (incluido el caso límite de 40.0 ms exactos,
  que no cuenta).
- **SC-003**: `dt_mean_ms` y `dt_std_ms` coinciden dentro de `1e-6` con el
  cálculo independiente sobre los mismos timestamps.
- **SC-004**: `GET /api/status` muestra los cuatro campos tanto en
  `state.windows.<puerto>` como en `state.workers.<puerto>`.
- **SC-005**: La suite de pruebas relevante pasa sin hardware conectado y sin
  abrir puertos serie; las pruebas existentes del pipeline y de la vista siguen
  pasando.
- **SC-006**: Con la captura `ejemplo4.txt`, la ventana completa reporta
  `rate_hz_effective = 11.10986421277066`, `dt_mean_ms = 90.0101010101016`,
  `dt_std_ms = 4.298214215731016` y `gap_count = 99`, con tolerancia `1e-6`.
- **SC-007**: Un fixture uniforme a ~11 Hz (100 frames, `dt = 90.909 ms`)
  reporta `rate_hz_effective ≈ 11.0`, `dt_std_ms ≈ 0` y `gap_count = 99`. Este
  último valor es correcto por definición: todos los intervalos de 90.9 ms
  superan el umbral de 40 ms, aunque la cadencia sea uniforme.
- **SC-008**: Un fixture bimodal de campo (~58 Hz efectivos: 55 % de intervalos
  `dt <= 6 ms` y 25 % de huecos de 40–75 ms) reporta
  `rate_hz_effective ≈ 58.2 ± 0.8`, `gap_count > 0` y `dt_std_ms` claramente
  mayor que el caso uniforme. Ambos escenarios deben procesarse sin error.
