---
work_package_id: WP01
title: Cálculo puro de métricas temporales
dependencies: []
requirement_refs:
- C-004
- FR-001
- FR-002
- FR-003
- FR-004
- FR-009
- NFR-003
- NFR-005
planning_base_branch: feat/vista-dash-en-vivo-flask-serial
merge_target_branch: feat/vista-dash-en-vivo-flask-serial
branch_strategy: Planning artifacts for this mission were generated on feat/vista-dash-en-vivo-flask-serial. During /spec-kitty.implement this WP may branch from a dependency-specific base, but completed changes must merge back into feat/vista-dash-en-vivo-flask-serial unless the human explicitly redirects the landing branch.
subtasks:
- T001
- T002
- T003
- T004
phase: Phase 1 - Cálculo puro
history:
- timestamp: '2026-12-05T03:15:01Z'
  agent: system
  action: Prompt generated via /spec-kitty.tasks
agent_profile: python-pedro
authoritative_surface: src/flask_serial/
create_intent:
- src/flask_serial/timing.py
- tests/test_timing_metrics.py
execution_mode: code_change
model: ''
owned_files:
- src/flask_serial/timing.py
- tests/test_timing_metrics.py
role: implementer
tags: []
task_type: implement
tracker_refs: []
---

# Work Package Prompt: WP01 – Cálculo puro de métricas temporales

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

Implementar `temporal_metrics(timestamps)` como función pura en
`src/flask_serial/timing.py`, con pruebas unitarias deterministas que fijen las
definiciones de la spec. Este WP no toca ventana, worker, rutas ni pipeline.

Criterios de éxito:

- `rate_hz_effective = (n - 1) / (t[-1] - t[0])` con `n >= 2` y `span > 0`.
- `dt_mean_ms` = media aritmética de `(t[i+1] - t[i]) * 1000`.
- `dt_std_ms` = desviación estándar **poblacional** (`statistics.pstdev`).
- `gap_count` = número de `dt > 40.0` ms (estricto).
- Casos degenerados devuelven `0.0`/`0` sin excepción.
- Pruebas en verde sin abrir hardware.

## Context & Constraints

- Spec: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/spec.md`
  (FR-001 a FR-004, FR-009; NFR-003, NFR-005; C-004).
- Plan: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/plan.md`
  (decisiones D1–D4).
- Modelo de datos: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/data-model.md`.
- Research: `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/research.md`.
- **No** modificar `csi_window.py`, `acquisition.py`, rutas, pipeline, Hampel,
  Savitzky-Golay ni AGC. WP02 hará la integración.
- **No** añadir dependencias: solo `math`/`statistics` de la biblioteca estándar.
- Python del proyecto: `envs/csienv/bin/python` (Python 3.13). `python` no está
  en el PATH.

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

### Subtask T001 – Crear el módulo `timing.py` y la función pública

- **Purpose**: Concentrar la definición numérica en un único lugar testeable,
  reutilizable por la ventana y por el worker sin duplicar fórmulas.
- **Steps**:
  1. Crear `src/flask_serial/timing.py`.
  2. Definir `GAP_THRESHOLD_MS = 40.0` como constante pública.
  3. Definir `def temporal_metrics(timestamps: Sequence[float]) -> dict[str, float | int]:`
     con docstring breve que documente unidades y casos degenerados.
  4. Convertir la secuencia a `list[float]` una sola vez; no mutar la entrada.
  5. Calcular `n`, `span = ts[-1] - ts[0]` y `dts_ms` con una comprensión.
  6. Devolver exactamente las cuatro claves:
     `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms`, `gap_count`.
  7. Asegurar tipos nativos: `float(...)` para las tres primeras, `int(...)`
     para `gap_count`. Evita `np.float64` u otros tipos no serializables.
- **Files**: `src/flask_serial/timing.py` (nuevo, ~40–60 líneas).
- **Parallel?**: Sí, respecto a T003; ambos parten de las fórmulas acordadas.
- **Notes**: No redondear. No imprimir. No registrar logs. Mantener el módulo
  importable sin Flask, sin pyserial y sin NumPy.

**Contrato esperado**:

```python
from flask_serial.timing import temporal_metrics

temporal_metrics([0.0, 0.1, 0.2])
# {
#   "rate_hz_effective": 10.0,
#   "dt_mean_ms": 100.0,
#   "dt_std_ms": 0.0,
#   "gap_count": 0,
# }
```

### Subtask T002 – Resolver casos degenerados y no monotonía

- **Purpose**: Garantizar que `/api/status` nunca falle por una ventana vacía,
  un solo frame o timestamps duplicados/desordenados.
- **Steps**:
  1. Si `n < 2`, devolver `rate_hz_effective = 0.0`, `dt_mean_ms = 0.0`,
     `dt_std_ms = 0.0`, `gap_count = 0`.
  2. Si `n >= 2` pero `span <= 0`, devolver `rate_hz_effective = 0.0` y **aun
     así** calcular media, desviación y huecos sobre los `dt` disponibles
     (pueden ser todos cero).
  3. No reordenar ni filtrar timestamps. Un `dt` negativo se conserva; la media
     y la desviación se calculan con los valores tal cual.
  4. Verificar que ninguna ruta lance `ZeroDivisionError`, `StatisticsError` ni
     `ValueError`.
- **Files**: `src/flask_serial/timing.py`.
- **Parallel?**: Sí, con T001 una vez existe la firma.
- **Notes**: Con `n = 2` y timestamps idénticos, `pstdev([0.0]) == 0.0`; evita
  `stdev`, que lanzaría `StatisticsError`.

### Subtask T003 – Fixtures deterministas y pruebas unitarias

- **Purpose**: Fijar el comportamiento con valores calculados a mano, sin
  depender de hardware ni de relojes reales.
- **Steps**:
  1. Crear `tests/test_timing_metrics.py` (plano, junto a los tests actuales).
  2. Añadir casos:
     - **Uniforme lento**: `[0.0, 0.1, 0.2, 0.3]` → tasa `10.0`, media
       `100.0`, desviación `0.0`, `gap_count = 3` (los tres intervalos superan
       40 ms; es la consecuencia esperada del umbral).
     - **Uniforme rápido**: `[0.0, 0.01, 0.02, 0.03]` → `gap_count = 0`.
     - **Bimodal de campo (~58 Hz)**: 55 % de intervalos de 5 ms, 25 % de
       huecos de 49.441 ms y 20 % de intervalos de 10 ms; comprobar
       `rate_hz_effective = 58.20020281888859`, `gap_count = 25` y
       `dt_std_ms = 18.84497634220948`, con tolerancia `1e-6`.
     - **Límite 40 ms**: un `dt` de exactamente `40.0` ms **no** cuenta; uno de
       `40.001` ms **sí** cuenta.
     - **Vacío y un frame**: los cuatro valores en cero.
     - **Duplicados**: `[5.0, 5.0, 5.0]` → tasa `0.0`, media `0.0`,
       desviación `0.0`, `gap_count = 0`.
     - **No monótono**: `[0.0, 0.2, 0.1, 0.3]` no lanza y conserva los `dt`
       negativos.
  3. Usar `pytest.approx(..., abs=1e-9)` para floats y comparación exacta para
     `gap_count`.
  4. Comprobar que el diccionario devuelto tiene exactamente las cuatro claves.
- **Files**: `tests/test_timing_metrics.py` (nuevo, ~120–160 líneas).
- **Parallel?**: Sí, con T001/T002.
- **Notes**: No crear `conftest.py`; el proyecto no lo usa. Importar
  `flask_serial.timing` directamente (el paquete está instalado en editable en
  `envs/csienv`).

### Subtask T004 – Prueba de referencia con `ejemplo4.txt`

- **Purpose**: Validar el cálculo contra una captura real disponible,
  cumpliendo el criterio de validación offline del usuario.
- **Steps**:
  1. Resolver la ruta con `Path(__file__).resolve().parents[1] / "ejemplo4.txt"`.
  2. Si el archivo no existe, `pytest.skip("ejemplo4.txt no disponible")`.
  3. Cargar el JSON y leer la clave `timestamps` (100 valores).
  4. Afirmar los valores exactos con tolerancia `1e-6`:
     - `rate_hz_effective ≈ 11.10986421277066`
     - `dt_mean_ms ≈ 90.0101010101016`
     - `dt_std_ms ≈ 4.298214215731016`
     - `gap_count == 99`
  5. Añadir un comentario que explique que la captura es uniforme (~90 ms) y
     que el patrón bimodal se cubre en T003.
- **Files**: `tests/test_timing_metrics.py`.
- **Parallel?**: No; depende de T001 y T003.
- **Notes**: `ejemplo4.txt` está en la raíz y no está versionado. La prueba
  debe ser omitible, nunca fallar por ausencia del archivo.

## Test Strategy

Obligatoria para este WP:

```bash
cd /home/lekzard117/Documentos/CSI-ESP
envs/csienv/bin/python -m pytest tests/test_timing_metrics.py -q
```

- Sin `conftest.py`, sin fixtures de red, sin puertos serie.
- Todas las pruebas deben ser deterministas y ejecutarse en < 1 s.
- Si `ejemplo4.txt` no existe, se espera `1 skipped` y el resto en verde.

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Usar `stdev` (muestral) | Usar `statistics.pstdev`; probar `n = 2`. |
| Umbral `>= 40` | Usar `>` estricto; probar 40.0 y 40.001. |
| Devolver tipos NumPy | Convertir a `float`/`int` nativos. |
| División por cero con `span = 0` | Guardas explícitas y prueba de duplicados. |
| Prueba frágil por `ejemplo4.txt` ausente | `pytest.skip` cuando falte el archivo. |

## Review Guidance

- Verificar que `timing.py` no importa Flask, serial, NumPy ni el pipeline.
- Verificar las cuatro claves exactas y los tipos nativos.
- Verificar el caso límite de 40 ms y la desviación poblacional.
- Verificar que no se modificó ningún archivo fuera de `owned_files`.
- Ejecutar la suite de este WP y confirmar el conteo de pruebas/skips.

## Activity Log

> **CRITICAL**: Activity log entries MUST be in chronological order (oldest first, newest last).

- 2026-12-05T03:15:01Z – system – Prompt created.

### Updating Status

Status is managed via `status.events.jsonl`. Use
`spec-kitty agent tasks move-task WP01 --to <status>` to change WP status.
