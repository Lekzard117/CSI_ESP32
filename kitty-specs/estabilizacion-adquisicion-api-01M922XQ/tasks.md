# Work Packages — Métricas temporales de adquisición

**Branch**: `feat/vista-dash-en-vivo-flask-serial` | **Date**: 2026-12-05 | **Plan**: [plan.md](./plan.md)
**Mission**: `estabilizacion-adquisicion-api-01M922XQ` | **Runtime timestamp**: `2026-12-05T03:15:01Z`

> **Tracking note**: `Txxx` rows below are reference rows, not checkboxes. Completion is event-sourced with
> `spec-kitty agent tasks mark-status T001 T002 --status done`. Do not tick markdown boxes.

**Branch contract (from canonical resolver)**
- Current branch at workflow start: `feat/vista-dash-en-vivo-flask-serial`
- Planning/base branch: `feat/vista-dash-en-vivo-flask-serial`
- Final merge target: `feat/vista-dash-en-vivo-flask-serial`
- `branch_matches_target: true`
- No worktrees are created by `/spec-kitty.tasks`; worktrees are allocated later per computed lane.

## Subtask Index

| ID | Description | WP | Parallel |
|----|-------------|----|----------|
| T001 | Crear `src/flask_serial/timing.py` con `temporal_metrics(timestamps)` | WP01 | [P] |
| T002 | Cubrir casos degenerados (`n < 2`, `span <= 0`, no monotonía) sin excepciones | WP01 | [P] |
| T003 | Crear fixtures deterministas en `tests/test_timing_metrics.py` (uniforme, bimodal, límite 40 ms) | WP01 | [P] |
| T004 | Añadir prueba de referencia con `ejemplo4.txt` omitible si el archivo no existe | WP01 | |
| T005 | Integrar `temporal_metrics` en `CsiWindow.stats` bajo el lock existente | WP02 | |
| T006 | Copiar las cuatro métricas en `AcquisitionWorker.stats` desde `self.window.stats` | WP02 | |
| T007 | Crear `tests/test_window_stats.py`: append real, rotación, worker y `AppState.status` | WP02 | |
| T008 | Ejecutar la suite completa y verificar `/api/status` con `test_client`, sin hardware | WP02 | |
| T009 | Crear `tests/test_performance.py`: métricas y JSON de `/api/latest` < 5 ms (NFR-001) | WP02 | [P] |
| T010 | Crear `tests/test_concurrency.py`: `append` concurrente con `stats`/`snapshot` (NFR-002) | WP02 | [P] |

`[P]` marks parallelism *within* a package across different files/concerns. WP01 has no dependencies; WP02 depends on WP01.

## Work Packages

---

### WP01: Cálculo puro de métricas temporales

**Goal**: Implementar y probar `temporal_metrics(timestamps)` como función pura, determinista y sin dependencias nuevas, con todas las definiciones numéricas de la spec.

**Priority**: HIGH — base del cálculo que consume WP02.

**Dependencies**: None.

**Independent Test**: `envs/csienv/bin/python -m pytest tests/test_timing_metrics.py -q` pasa sin importar Flask, sin abrir puertos y sin hardware.

**Prompt file**: `tasks/WP01-timing-metrics-core.md`

**Estimated prompt size**: ~300 lines

**Subtask count**: 4

#### Included Subtasks

T001 Crear `src/flask_serial/timing.py` con `temporal_metrics(timestamps)` (WP01)
T002 Cubrir casos degenerados (`n < 2`, `span <= 0`, no monotonía) sin excepciones (WP01)
T003 Crear fixtures deterministas en `tests/test_timing_metrics.py` (uniforme, bimodal, límite 40 ms) (WP01)
T004 Añadir prueba de referencia con `ejemplo4.txt` omitible si el archivo no existe (WP01)

#### Implementation Sketch

1. Crear `src/flask_serial/timing.py` con constantes `GAP_THRESHOLD_MS = 40.0` y
   la función `temporal_metrics(timestamps: Sequence[float]) -> dict[str, float | int]`.
2. Implementar las fórmulas de `data-model.md`: tasa `(n-1)/span`, media,
   `pstdev` poblacional y conteo estricto de `dt > 40.0`.
3. Resolver los casos degenerados con valores `0.0`/`0` y sin lanzar.
4. Escribir pruebas unitarias con timestamps explícitos y resultados esperados
   calculados a mano, incluyendo el límite exacto de 40 ms.
5. Añadir la prueba de `ejemplo4.txt` usando `pytest.skip` si el archivo no
   está presente; fijar los valores de referencia de la spec.

#### Parallel Opportunities

- T001 y T003 pueden abordarse en paralelo desde las fórmulas acordadas, pero
  el archivo de test debe importar la función ya definida.
- T002 y T004 son independientes entre sí una vez existe la firma.

#### Dependencies

- Ninguna. Este WP no toca código existente.

#### Risks

- Usar `stdev` en lugar de `pstdev` rompe el caso `n = 2` y los valores de
  referencia.
- Contar `dt >= 40` en lugar de `dt > 40` cambia `gap_count` en el caso límite.
- `ejemplo4.txt` no está versionado; la prueba no debe fallar si falta.

---

### WP02: Exposición en ventana, worker y endpoint

**Goal**: Publicar las métricas en `CsiWindow.stats` y `AcquisitionWorker.stats`, demostrando que `/api/status` las muestra sin alterar el pipeline ni los campos existentes.

**Priority**: HIGH — criterio de aceptación del brief.

**Dependencies**: WP01.

**Independent Test**: `envs/csienv/bin/python -m pytest tests/test_window_stats.py tests/test_performance.py tests/test_concurrency.py -q` pasa con frames sintéticos; `/api/status` incluye los cuatro campos en `windows` y `workers`.

**Prompt file**: `tasks/WP02-expose-window-worker-stats.md`

**Estimated prompt size**: ~430 lines

**Subtask count**: 6

#### Included Subtasks

T005 Integrar `temporal_metrics` en `CsiWindow.stats` bajo el lock existente (WP02)
T006 Copiar las cuatro métricas en `AcquisitionWorker.stats` desde `self.window.stats` (WP02)
T007 Crear `tests/test_window_stats.py`: append real, rotación, worker y `AppState.status` (WP02)
T008 Ejecutar la suite completa y verificar `/api/status` con `test_client`, sin hardware (WP02)
T009 Crear `tests/test_performance.py`: métricas y JSON de `/api/latest` < 5 ms (WP02)
T010 Crear `tests/test_concurrency.py`: `append` concurrente con `stats`/`snapshot` (WP02)

#### Implementation Sketch

1. Importar `temporal_metrics` en `csi_window.py` y, dentro del `with self._lock`
   de `stats`, construir la lista de timestamps de `self._frames` y mezclar el
   resultado en el diccionario existente.
2. En `acquisition.py`, tras construir el diccionario actual, leer
   `self.window.stats` y copiar solo las cuatro claves nuevas; no duplicar la
   fórmula ni añadir estado.
3. Crear `tests/test_window_stats.py` con `CsiFrame` sintéticos: ventana llena,
   rotación (el frame expulsado deja de contar), límite de 40 ms, un solo frame
   y worker con ventana vacía.
4. Verificar el contrato HTTP con `create_app({"TESTING": True})` y
   `test_client().get("/api/status")`, comprobando presencia y tipos de los
   campos, y que las claves previas siguen ahí.
5. Añadir `tests/test_performance.py` (métricas y JSON de `/api/latest` < 5 ms)
   y `tests/test_concurrency.py` (`append` concurrente con `stats`/`snapshot`).

#### Parallel Opportunities

- T005 y T006 tocan archivos distintos y pueden prepararse en paralelo, pero
  T006 depende de la forma final de `CsiWindow.stats`.
- T007 puede escribirse mientras se implementa, siempre que use la API pública
  `stats`.

#### Dependencies

- WP01 (firma y semántica de `temporal_metrics`).

#### Risks

- Llamar a `self.window.stats` dentro de `worker.stats` debe evitar locks
  anidados; la ventana no llama de vuelta al worker, así que no hay ciclo.
- Serializar `np.float64` puede fallar en JSON; convertir a `float`/`int`
  nativos en `temporal_metrics` (WP01) y no en las rutas.
- No eliminar ni renombrar campos existentes de `stats` ni de `/api/status`.
