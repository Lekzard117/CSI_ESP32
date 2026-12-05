# Implementation Plan: Estabilización de Adquisición y API

**Branch**: `feat/vista-dash-en-vivo-flask-serial` | **Date**: 2026-12-05 | **Spec**: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/spec.md`
**Input**: Feature specification from `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/spec.md`

## Summary

Añadir un cálculo puro de métricas temporales (`rate_hz_effective`,
`dt_mean_ms`, `dt_std_ms`, `gap_count`) sobre los timestamps de los frames que
la `CsiWindow` ya retiene, y exponerlo en `CsiWindow.stats` y
`AcquisitionWorker.stats`. El endpoint existente `/api/status` ya publica ambos
diccionarios, por lo que no requiere cambios de contrato: los cuatro campos son
aditivos.

El cálculo vive en un módulo independiente sin estado, se invoca bajo el lock
de la ventana y no toca Hampel, Savitzky-Golay, AGC ni ningún parámetro del
pipeline.

## Technical Context

**Language/Version**: Python 3.13 (venv `envs/csienv`); código compatible con
Python ≥ 3.10 según `pyproject.toml`.
**Primary Dependencies**: Flask, NumPy (ya presentes). El cálculo usa solo la
biblioteca estándar (`math`, tipado).
**Storage**: N/A — métricas derivadas en memoria; no se persisten.
**Testing**: pytest (`envs/csienv/bin/python -m pytest`), pruebas unitarias con
timestamps sintéticos y una prueba de integración con `ejemplo4.txt` cargado
desde disco sin abrir puerto serie.
**Target Platform**: Servidor de borde Linux conectado por UART al ESP32.
**Project Type**: Single project — paquete `src/flask_serial`.
**Performance Goals**: Cálculo de métricas para 100 frames < 5 ms (NFR-001).
**Constraints**: No modificar el pipeline; no añadir dependencias; no acumular
buffers ilimitados; el cálculo debe tolerar timestamps de uptime y ventanas
degeneradas.
**Scale/Scope**: Una ventana por puerto; típicamente 1–2 puertos y 100 frames
por ventana.

## Charter Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | Charter expectation | Plan response | Status |
|------|---------------------|---------------|--------|
| Testing | No hay framework formal; verificación empírica | Se añaden pruebas pytest deterministas con fixtures y captura real, sin hardware | PASS |
| Performance | Captura en tiempo real sin bufferización excesiva | Métricas O(n) sobre ≤100 frames, sin buffers nuevos; presupuesto <5 ms | PASS |
| Deployment | Servidor Flask de borde + ESP32 por UART | Sin cambios de despliegue; funciona con y sin dispositivo conectado | PASS |
| Documentation | Mantener documentación sincronizada | Se actualizan `quickstart.md` y docs de API de la misión | PASS |
| Risk boundaries | Pérdida de paquetes por saturación serial | `gap_count` y `rate_hz_effective` hacen visible ese riesgo en vez de ocultarlo | PASS |

No hay violaciones que requieran justificación en Complexity Tracking.

## Project Structure

### Documentation (this mission)

```
kitty-specs/estabilizacion-adquisicion-api-01M922XQ/
├── plan.md              # This file
├── spec.md              # Mission specification
├── research.md          # Phase 0 output (decisiones técnicas)
├── data-model.md        # Phase 1 output (forma de las métricas)
├── quickstart.md        # Phase 1 output (cómo validar sin hardware)
├── contracts/           # Phase 1 output (contrato de /api/status)
└── tasks.md             # Phase 2 output (/spec-kitty.tasks)
```

### Source Code (repository root)

```
src/flask_serial/
├── timing.py            # NUEVO — cálculo puro de métricas temporales
├── csi_window.py        # MODIFICADO — stats incluye las 4 métricas
├── acquisition.py       # MODIFICADO — stats delega las métricas a la ventana
├── routes/health.py     # SIN CAMBIOS — /api/status ya publica state.status
└── state.py             # SIN CAMBIOS — agrega worker.stats y window.stats

tests/
├── test_timing_metrics.py   # NUEVO — cálculo puro y casos límite
├── test_window_stats.py     # NUEVO — ventana, rotación y worker
└── views/                   # EXISTENTE — debe seguir pasando
```

**Structure Decision**: Se mantiene el layout plano actual del paquete
`flask_serial` y de `tests/`. El cálculo se aísla en `timing.py` para poder
probarlo sin Flask, sin serial y sin ventana.

## Design Decisions

### D1 — Fuente de las métricas: ventana, no acumulado histórico

`CsiWindow.stats` calcula sobre los frames actualmente en el `deque`. Esto
satisface el criterio "tasa real de la ventana actual" y evita estado
acumulativo o memoria ilimitada. `AcquisitionWorker.stats` reutiliza
`self.window.stats` y copia los cuatro campos, de modo que worker y ventana
nunca discrepan y no se duplica la fórmula.

### D2 — Timestamps: solo diferencias dentro de la ventana

`CsiFrame.timestamp` proviene de `real_timestamp` o `local_timestamp / 1e6` y
puede ser uptime del ESP32. Por eso las métricas usan exclusivamente
`t[i+1] - t[i]` y `t[-1] - t[0]`; nunca `time.time()` del host. Esto es
independiente del fix de frescura de la vista, que sí usa el reloj del host.

### D3 — Definiciones numéricas

- `n = len(timestamps)`; `dts_ms[i] = (t[i+1] - t[i]) * 1000.0`.
- `rate_hz_effective = (n - 1) / (t[-1] - t[0])` si `n >= 2` y `span > 0`;
  en otro caso `0.0`.
- `dt_mean_ms = mean(dts_ms)` (aritmética).
- `dt_std_ms` = desviación estándar **poblacional** (`statistics.pstdev`),
  porque la ventana es el universo observado, no una muestra.
- `gap_count = sum(1 for dt in dts_ms if dt > 40.0)` — estricto.
- Ventana con `n < 2`: los cuatro valores son `0.0`/`0` y no se lanza excepción.
- Timestamps no monótonos: se calculan los `dt` tal cual (pueden ser negativos);
  no se reordena ni se descarta nada, y no se lanza excepción.

### D4 — Sin caché

El cálculo es O(n) con n ≤ tamaño de ventana (100 por defecto). Se ejecuta en
cada llamada a `stats`, bajo el lock existente, garantizando una instantánea
coherente sin invalidación manual.

## Implementation Concern Map

### IC-01 — Cálculo puro de métricas temporales

- **Purpose**: Concentrar las definiciones numéricas en una función sin estado,
  testeable de forma aislada y reutilizable por ventana y worker.
- **Relevant requirements**: FR-001, FR-002, FR-003, FR-004, FR-009, NFR-003,
  NFR-005, C-004.
- **Affected surfaces**: `src/flask_serial/timing.py` (nuevo),
  `tests/test_timing_metrics.py` (nuevo).
- **Sequencing/depends-on**: none.
- **Risks**: Elegir mal `ddof` o el manejo de `span = 0` produce valores
  silenciosamente incorrectos; las pruebas deben fijar ambos.

### IC-02 — Exposición en ventana y worker

- **Purpose**: Publicar las métricas en `CsiWindow.stats` y
  `AcquisitionWorker.stats` sin duplicar lógica ni romper campos existentes.
- **Relevant requirements**: FR-005, FR-006, FR-008, FR-010, NFR-001, NFR-002,
  C-003.
- **Affected surfaces**: `src/flask_serial/csi_window.py`,
  `src/flask_serial/acquisition.py`, `tests/test_window_stats.py` (nuevo).
- **Sequencing/depends-on**: IC-01.
- **Risks**: Llamar a `window.stats` desde `worker.stats` mientras el worker
  escribe puede degradar el lock; el cálculo es corto y se mantiene dentro del
  lock ya existente.

### IC-03 — Validación offline y documentación operativa

- **Purpose**: Demostrar el criterio de aceptación con `ejemplo4.txt` y con
  fixtures bimodales, y documentar cómo consultar las métricas sin hardware.
- **Relevant requirements**: SC-004, SC-005, SC-006, NFR-004, C-002, C-005.
- **Affected surfaces**: `tests/test_timing_metrics.py`,
  `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/quickstart.md`,
  `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/contracts/`.
- **Sequencing/depends-on**: IC-01, IC-02.
- **Risks**: `ejemplo4.txt` está en la raíz y no versionado; la prueba debe
  omitirse limpiamente si el archivo no existe, sin volver frágil la suite.

## Complexity Tracking

*Sin violaciones del charter; no aplica.*
