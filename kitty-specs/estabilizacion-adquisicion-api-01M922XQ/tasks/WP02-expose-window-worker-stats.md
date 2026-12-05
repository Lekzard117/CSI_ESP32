---
work_package_id: WP02
title: Exposición en ventana, worker y endpoint
dependencies:
- WP01
requirement_refs:
- C-001
- C-003
- FR-005
- FR-006
- FR-007
- FR-008
- FR-010
- NFR-001
- NFR-002
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
subtasks:
- T005
- T006
- T007
- T008
- T009
- T010
phase: Phase 2 - Integración y exposición
history:
- timestamp: '2026-12-05T03:15:01Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: src/flask_serial/
create_intent:
- tests/test_window_stats.py
- tests/test_performance.py
- tests/test_concurrency.py
execution_mode: code_change
model: ''
owned_files:
- src/flask_serial/csi_window.py
- src/flask_serial/acquisition.py
- tests/test_window_stats.py
- tests/test_performance.py
- tests/test_concurrency.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP02 – Exposición en ventana, worker y endpoint

## ⚡ Do This First: Load Agent Profile

Use the `/ad-hoc-profile-load` skill to load the agent profile specified in the frontmatter (or any user-defined profile), and behave according to its guidance before parsing the rest of this prompt.

- **Profile**: `python-pedro`
- **Role**: `implementer`
- **Agent/tool**: `opencode`

If no profile is specified, run `spec-kitty agent profile list` and select the best match for this work package's `task_type` and `authoritative_surface`.

---

## ⚠️ IMPORTANT: Review Feedback

**Read this first if you are implementing this task!**

- **Has review feedback?**: Check the `review_ref` field in the event log (via `spec-kitty agent tasks status` or the Activity Log below).
- **You must address all feedback** before your work is complete. Feedback items are your implementation TODO list.
- **Report progress**: As you address each feedback item, update the Activity Log explaining what you changed.

---

## Review Feedback

*[If this WP was returned from review, the reviewer feedback reference appears in the Activity Log below or in the status event log.]*

---

## Markdown Formatting

Wrap HTML/XML tags in backticks: `` `<div>` ``, `` `<script>` ``.
Use language identifiers in code blocks: ````python`, ````bash`.

---

## Objectives & Success Criteria

Publicar `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms` y `gap_count` en
`CsiWindow.stats` y `AcquisitionWorker.stats`, de modo que
`GET /api/status` los muestre en `state.windows.<puerto>` y
`state.workers.<puerto>` sin cambiar campos existentes ni tocar el pipeline.

Criterios de éxito:

- La ventana calcula sobre los frames que retiene en ese instante.
- El worker devuelve exactamente los mismos cuatro valores que su ventana.
- `/api/status` responde 200 y conserva todas las claves previas.
- Ventana vacía, un frame y worker sin datos no lanzan excepción.
- La suite existente (`tests/views`, `tests/test_parser.py`,
  `tests/test_pipeline.py`, `tests/test_reader.py`) sigue pasando.

## Context & Constraints

- Spec: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/spec.md`
  (FR-005 a FR-008, FR-010; NFR-001, NFR-002; C-001, C-003).
- Plan: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/plan.md`
  (D1, D4; mapa de concerns IC-02).
- Modelo: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/data-model.md`.
- Contrato: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/contracts/api-status-metrics.md`.
- Depende de WP01: `temporal_metrics` ya existe en
  `src/flask_serial/timing.py`.
- **No** modificar Hampel, Savitzky-Golay, AGC, `pipeline.py`, `routes/`,
  `state.py` ni `store.py`.
- Python del proyecto: `envs/csienv/bin/python`.

## Branch Strategy

- **Strategy**: Planning artifacts for this mission were generated on
  `feat/vista-dash-en-vivo-flask-serial`. During `/spec-kitty.implement` this WP
  may branch from a dependency-specific base, but completed changes must merge
  back into `feat/vista-dash-en-vivo-flask-serial` unless the human explicitly
  redirects the landing branch.
- **Planning base branch**: `feat/vista-dash-en-vivo-flask-serial`
- **Merge target branch**: `feat/vista-dash-en-vivo-flask-serial`

> These fields are populated automatically by `spec-kitty agent mission tasks`.
> Do NOT change them manually unless you are certain the branch topology has changed.

## Subtasks & Detailed Guidance

### Subtask T005 – Integrar el cálculo en `CsiWindow.stats`

- **Purpose**: Que la ventana reporte la cadencia real de los frames que
  contiene, junto a sus contadores actuales.
- **Steps**:
  1. En `src/flask_serial/csi_window.py`, importar
     `from flask_serial.timing import temporal_metrics`.
  2. Localizar `CsiWindow.stats`; ya abre `with self._lock:`.
  3. Dentro del lock, construir `timestamps = [frame.timestamp for frame in self._frames]`.
  4. Llamar `metrics = temporal_metrics(timestamps)`.
  5. Ampliar el diccionario existente con `**metrics` al final, sin eliminar ni
     renombrar `size`, `buffered`, `ready`, `total_seen`, `total_accepted`,
     `total_rejected` ni `rejection_rate`.
  6. Mantener el cálculo dentro del lock para que la instantánea sea coherente
     con `buffered`.
- **Files**: `src/flask_serial/csi_window.py` (~6 líneas netas).
- **Parallel?**: Sí, respecto a T007; no respecto a T006 (T006 consume la
  forma final).
- **Notes**: No añadir caché ni atributos nuevos. No tocar
  `CsiWindowSnapshot` ni `from_frames`.

**Forma esperada**:

```python
def stats(self) -> dict:
    with self._lock:
        timestamps = [frame.timestamp for frame in self._frames]
        return {
            "size": self.size,
            "buffered": len(self._frames),
            "ready": len(self._frames) >= self.size,
            "total_seen": self._total_seen,
            "total_accepted": self._total_accepted,
            "total_rejected": self._total_rejected,
            "rejection_rate": (
                self._total_rejected / self._total_seen
                if self._total_seen else 0.0
            ),
            **temporal_metrics(timestamps),
        }
```

### Subtask T006 – Exponer las métricas en `AcquisitionWorker.stats`

- **Purpose**: Que el worker reporte la misma cadencia que la ventana que
  alimenta, sin duplicar la fórmula ni acumular estado histórico.
- **Steps**:
  1. En `src/flask_serial/acquisition.py`, dentro de `stats`, construir el
     diccionario actual sin cambios.
  2. Leer `window_stats = self.window.stats` (la ventana siempre existe en el
     constructor actual).
  3. Copiar solo las cuatro claves nuevas:
     `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms`, `gap_count`.
  4. Devolver el diccionario combinado. Conserva `port`, `alive`,
     `frames_ingested`, `frames_dropped`, `last_frame_age_s` y
     `compensate_agc`.
  5. No añadir contadores, listas ni atributos de instancia.
- **Files**: `src/flask_serial/acquisition.py` (~8 líneas netas).
- **Parallel?**: No; depende de T005.
- **Notes**: Evita llamar `self.window.stats` dos veces. No hay riesgo de
  deadlock: la ventana no llama al worker.

**Forma esperada**:

```python
def stats(self) -> dict:
    window_stats = self.window.stats
    return {
        "port": self.reader.port,
        "alive": self._thread.is_alive() if self._thread else False,
        "frames_ingested": self._frames_ingested,
        "frames_dropped": self._frames_dropped,
        "last_frame_age_s": (
            time.time() - self._last_frame_ts if self._last_frame_ts else None
        ),
        "compensate_agc": self.compensate_agc,
        "rate_hz_effective": window_stats["rate_hz_effective"],
        "dt_mean_ms": window_stats["dt_mean_ms"],
        "dt_std_ms": window_stats["dt_std_ms"],
        "gap_count": window_stats["gap_count"],
    }
```

### Subtask T007 – Pruebas de ventana, rotación y worker

- **Purpose**: Demostrar que las métricas siguen a la ventana actual, que la
  rotación expulsa contribuciones antiguas y que el worker no diverge.
- **Steps**:
  1. Crear `tests/test_window_stats.py` (plano).
  2. Construir `CsiFrame` sintéticos con los campos mínimos requeridos por el
     dataclass (revisa `src/flask_serial/csi_frame.py`); usa `timestamp` como
     variable controlada y un vector complejo de 2–3 subportadoras.
  3. Casos obligatorios:
     - **Ventana llena uniforme**: 100 frames cada 10 ms → tasa `100.0`,
       `gap_count = 0`, `buffered = 100`.
     - **Rotación**: `CsiWindow(size=3)` con timestamps `[0.0, 0.1, 0.2]`;
       añadir `0.2 + 1.0` y comprobar que la tasa pasa a reflejar solo
       `[0.1, 0.2, 1.2]` (el primer frame ya no cuenta).
     - **Huecos**: ventana con un `dt` de 50 ms → `gap_count >= 1`; verificar
       el valor exacto.
     - **Ventana vacía y un frame**: las cuatro claves en cero, sin excepción.
     - **Worker**: construir `AcquisitionWorker` con un reader falso que solo
       exponga `port`, y una ventana con frames; comprobar que los cuatro
       valores del worker igualan los de `window.stats`.
     - **Worker con ventana vacía**: valores en cero, sin excepción.
  4. Usar `pytest.approx` para floats y comparación exacta para `gap_count`.
  5. No arrancar el hilo del worker: instanciarlo y llamar `stats` directamente.
- **Files**: `tests/test_window_stats.py` (nuevo, ~150–200 líneas).
- **Parallel?**: Sí, con T005.
- **Notes**: `AcquisitionWorker.__init__` puede requerir `compensate_agc` y
  crear el hilo; revisa la firma real antes de escribir el stub del reader.
  No uses puertos serie reales.

### Subtask T008 – Verificación del contrato `/api/status` y regresión

- **Purpose**: Cerrar el criterio de aceptación del brief verificando el
  endpoint real con el `test_client` de Flask, sin hardware.
- **Steps**:
  1. En `tests/test_window_stats.py`, crear una app con
     `create_app({"TESTING": True})` y sustituir el estado global por uno con
     una ventana sembrada (patrón similar a `tests/views/test_routes.py`).
  2. Llamar `client.get("/api/status")` y afirmar:
     - `status_code == 200`.
     - `state.windows[<puerto>]` contiene las cuatro claves con tipos
       `float`/`int`.
     - `state.workers[<puerto>]` contiene las mismas cuatro claves.
     - Las claves previas (`buffered`, `ready`, `size`, `frames_ingested`,
       `frames_dropped`, `rejection_rate`, etc.) siguen presentes.
  3. Ejecutar la suite completa:
     `envs/csienv/bin/python -m pytest tests -q`.
  4. Confirmar que `tests/views` sigue en verde y anotar el total en el
     Activity Log.
- **Files**: `tests/test_window_stats.py`.
- **Parallel?**: No; cierra el WP.
- **Notes**: Si `create_app` arranca `app_state` y abre puertos, revisa
  `src/flask_serial/__init__.py` para inyectar el estado antes de la primera
  petición; no permitas que la prueba abra `/dev/ttyACM0`. Alternativa válida:
  probar `AppState.status` con dobles y reservar `test_client` para una app con
  estado inyectado.

### Subtask T009 – Prueba de rendimiento NFR-001

- **Purpose**: Verificar que la ruta crítica de lectura y las métricas cumplen
  el presupuesto de 5 ms para 100 frames.
- **Steps**:
  1. Crear `tests/test_performance.py` (plano).
  2. Sembrar una `CsiWindow(size=100, n_subcarriers=53)` con 100 `CsiFrame`
     válidos y timestamps conocidos (no usar `time.time()`).
  3. Medir el cálculo puro:
     `temporal_metrics([f.timestamp for f in frames])` en un bucle de N
     repeticiones; afirmar que la mediana (o el mejor tiempo) < 5 ms.
  4. Medir la construcción del JSON de `/api/latest`:
     - obtener `snap = window.snapshot()`,
     - construir el mismo diccionario que `routes/processing.py` (shape,
       timestamps, rssi, macs, amplitudes),
     - serializar con `json.dumps(payload)`,
     - afirmar que la mediana < 5 ms.
  5. Usar `time.perf_counter()` y `statistics.median`; repetir al menos 5 veces
     y tomar la mediana para tolerar ruido del host.
  6. No abrir puertos ni arrancar Flask; la prueba es de unidad.
- **Files**: `tests/test_performance.py` (nuevo, ~80–120 líneas).
- **Parallel?**: Sí, con T010.
- **Notes**: El umbral es 5 ms (NFR-001). Si el host es muy lento, documentar
  el valor medido en el mensaje de la aserción para facilitar diagnóstico; no
  silenciar el fallo con un umbral arbitrariamente alto.

### Subtask T010 – Prueba de concurrencia NFR-002

- **Purpose**: Demostrar que `CsiWindow` mantiene una instantánea coherente
  cuando la ingesta y la consulta ocurren a la vez.
- **Steps**:
  1. Crear `tests/test_concurrency.py` (plano).
  2. Lanzar 2–4 hilos productores que llamen `window.append(frame)` con
     timestamps monótonos por hilo durante un número fijo de iteraciones
     (p. ej. 200 cada uno).
  3. Mientras los productores trabajan, el hilo principal consulta
     repetidamente `window.stats` y `window.snapshot()`.
  4. Afirmar:
     - ninguna llamada lanza excepción;
     - `stats["buffered"] <= window.size`;
     - `0 <= stats["gap_count"] <= n - 1`;
     - `stats["rate_hz_effective"] >= 0` y es finito;
     - `snapshot()` no devuelve `None` una vez hay al menos un frame aceptado.
  5. Unir los hilos con `join(timeout=...)` y fallar si alguno sigue vivo.
  6. No usar `time.sleep` prolongados; el test debe terminar en < 2 s.
- **Files**: `tests/test_concurrency.py` (nuevo, ~90–130 líneas).
- **Parallel?**: Sí, con T009.
- **Notes**: `append` toma el lock y `stats`/`snapshot` también, así que no
  debería haber carreras; la prueba documenta y protege esa garantía.

## Test Strategy

Obligatoria para este WP:

```bash
cd /home/lekzard117/Documentos/CSI-ESP
envs/csienv/bin/python -m pytest tests/test_window_stats.py -q
envs/csienv/bin/python -m pytest tests/test_performance.py tests/test_concurrency.py -q
envs/csienv/bin/python -m pytest tests -q
```

- Sin hardware, sin abrir puertos serie, sin servidores en segundo plano.
- Las pruebas deben ser deterministas y no depender del reloj del sistema
  (las de rendimiento usan umbrales holgados y medianas).

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Deadlock por locks anidados | El worker solo lee `window.stats`; la ventana no llama al worker. |
| Campos existentes eliminados | Añadir con `**metrics` / claves extra, nunca reemplazar el dict. |
| Métricas del worker divergen | Copiar de `window.stats`, no recalcular. |
| Serialización de `np.float64` | WP01 devuelve tipos nativos; verificar en el test del endpoint. |
| La prueba abre el puerto real | Inyectar estado/ventana y usar dobles; no llamar a `AppState.start()`. |
| `CsiFrame` con campos obligatorios | Revisar `src/flask_serial/csi_frame.py` antes de construir fixtures. |

## Review Guidance

- Verificar que solo se tocaron `csi_window.py`, `acquisition.py` y el test
  nuevo.
- Verificar que el pipeline y las rutas no cambiaron.
- Verificar la semántica de ventana actual (rotación) y la igualdad
  worker/ventana.
- Verificar que `/api/status` conserva el contrato previo y añade los cuatro
  campos.
- Ejecutar `pytest tests -q` y revisar el total.

## Activity Log

> **CRITICAL**: Activity log entries MUST be in chronological order (oldest first, newest last).

- 2026-12-05T03:15:01Z – system – Prompt created.

### Updating Status

Status is managed via `status.events.jsonl`. Use
`spec-kitty agent tasks move-task WP02 --to <status>` to change WP status.
