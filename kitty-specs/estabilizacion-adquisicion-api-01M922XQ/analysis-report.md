---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: estabilizacion-adquisicion-api-01M922XQ
mission_id: 01M922XQD42TFFYETHC4YT4095
generated_at: '2026-12-05T03:20:00.614750+00:00'
analyzer_agent: opencode
input_artifacts:
  spec.md:
    path: kitty-specs/estabilizacion-adquisicion-api-01M922XQ/spec.md
    sha256: 5d1ba25cfb576942ab143fe929915d29e3aa47f25bc7892cd30e964c403c9637
  plan.md:
    path: kitty-specs/estabilizacion-adquisicion-api-01M922XQ/plan.md
    sha256: 979ba91378803c114a73de6a945ae1d55aa0218e241e4d33df3effc376bf3ebd
  tasks.md:
    path: kitty-specs/estabilizacion-adquisicion-api-01M922XQ/tasks.md
    sha256: a8b6a54cd189f8471364057c671af04837579d037e8ec1bad36a0c223b8cade6
  charter:
    path: .kittify/charter/charter.yaml
    sha256: 02f4a509a69d67f85b7aa0b160fb53ce56e30118c035d5e0fe04e0548ba513b0
verdict: blocked
issue_counts:
  medium: 4
  high: 2
  low: 0
  critical: 0
  info: 0
findings:
- id: I1
  severity: high
  category: inconsistency
  summary: La fórmula de tasa usa (n-1)/span, pero el brief pide frames totales / span (n/span).
- id: I2
  severity: high
  category: inconsistency
  summary: Los valores de referencia de ejemplo4.txt en WP01/quickstart están redondeados más allá de la tolerancia 1e-6 declarada.
- id: I3
  severity: medium
  category: inconsistency
  summary: plan.md declara Python >=3.10, pero pyproject.toml exige >=3.11.
- id: C1
  severity: medium
  category: coverage
  summary: NFR-001 (cálculo <5 ms para 100 frames) no tiene tarea ni paso que lo mida.
- id: C2
  severity: medium
  category: coverage
  summary: NFR-002 (instantánea coherente bajo lock) no tiene prueba de concurrencia.
- id: A1
  severity: medium
  category: artifact
  summary: research.md, data-model.md, quickstart.md y contracts/ existen pero no están versionados en HEAD.
---

## Specification Analysis Report

**Mission**: `estabilizacion-adquisicion-api-01M922XQ`
**Artifacts**: `spec.md`, `plan.md`, `tasks.md` (+ `data-model.md`, `research.md`, `quickstart.md`, `contracts/`)
**Charter**: `.kittify/charter/charter.md` — cargado; sin violaciones de principios MUST.

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
| I1 | Inconsistency | HIGH | `spec.md` FR-001/SC-001; brief del usuario | La spec define `rate_hz_effective = (n - 1) / span`; el brief pide "Frames totales / (último - primer timestamp)", que literalmente es `n / span`. Con `ejemplo4.txt` la diferencia es 11.1099 Hz vs 11.2201 Hz. | Decidir una fórmula. Si se mantiene `(n-1)/span`, documentar en la spec que se usan intervalos (n-1) y que el brief se interpreta como intervalo medido; si no, cambiar a `n/span` en spec, data-model, quickstart y WPs. |
| I2 | Inconsistency | HIGH | `tasks/WP01-timing-metrics-core.md` T004; `quickstart.md` §3 | La prueba exige tolerancia `1e-6` pero fija `rate ≈ 11.1104`, `dt_mean ≈ 90.0101`, `dt_std ≈ 4.2980`. Los valores reales son `11.10986421277066`, `90.0101010101016`, `4.298214215731016`; los dos últimos difieren más de `1e-6` y la prueba fallaría. | Sustituir por los valores completos (o reducir la tolerancia a `1e-3` de forma explícita). Alinear quickstart y WP01 con la misma cifra. |
| I3 | Inconsistency | MEDIUM | `plan.md` Technical Context | El plan dice "compatible con Python ≥ 3.10"; `pyproject.toml` declara `requires-python = ">=3.11"`. | Corregir el plan a `>=3.11` (o el mínimo real que se quiera soportar). |
| C1 | Coverage Gaps | MEDIUM | `spec.md` NFR-001; `tasks.md` WP01/WP02 | No hay tarea ni paso que mida el presupuesto "<5 ms para 100 frames". `T008` solo ejecuta la suite funcional. | Añadir a T003 o T008 una medición con `time.perf_counter` sobre 100 frames y una aserción holgada (p. ej. <5 ms) o documentar que se valida manualmente. |
| C2 | Coverage Gaps | MEDIUM | `spec.md` NFR-002; `tasks.md` WP02 | No se prueba la coherencia bajo concurrencia (`append` mientras se consulta `stats`). | Añadir a T007 una prueba con hilos que haga `append` y `stats` concurrentes y verifique ausencia de excepciones y de lecturas incoherentes (`buffered` vs. longitud de timestamps). |
| A1 | Artifact Integrity | MEDIUM | `kitty-specs/estabilizacion-adquisicion-api-01M922XQ/` | `research.md`, `data-model.md`, `quickstart.md` y `contracts/` están en disco pero sin trackear (`??`); solo `spec.md`, `plan.md`, `tasks.md` y las WPs están en HEAD. | Versionar los cuatro artefactos de planificación junto con la misión para que un checkout limpio los tenga. |

### Coverage Summary Table

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 rate-hz-effective | Yes | T001, T002, T003 | Cubierto; fórmula en disputa (I1). |
| FR-002 dt-mean-ms | Yes | T001, T003 | Cubierto. |
| FR-003 dt-std-ms | Yes | T001, T003 | Cubierto; `pstdev` fijado. |
| FR-004 gap-count | Yes | T001, T003 | Cubierto; límite 40 ms probado. |
| FR-005 window-stats | Yes | T005 | Cubierto. |
| FR-006 worker-stats | Yes | T006 | Cubierto. |
| FR-007 status-endpoint | Yes | T008 | Cubierto vía `test_client`. |
| FR-008 on-demand | Yes | T005 | Cubierto por cálculo dentro de `stats`. |
| FR-009 degenerate | Yes | T002, T007 | Cubierto. |
| FR-010 per-port isolation | Yes | T007 | Cubierto parcialmente (una ventana); no hay prueba multi-puerto explícita. |
| NFR-001 cost <5 ms | No | — | C1. |
| NFR-002 concurrency | No | — | C2. |
| NFR-003 precision | Yes (parcial) | T003 | `pytest.approx` con `1e-9`; en conflicto con I2. |
| NFR-004 offline validation | Yes | T004, T008 | Cubierto. |
| NFR-005 bounded memory | Yes (implícito) | T005 | Sin buffer nuevo; no hay aserción explícita. |
| C-001 pipeline intact | Yes | T008 | Suite completa como regresión. |
| C-002 device timestamps | Yes | T001, T005 | Solo diferencias. |
| C-003 API compatibility | Yes | T008 | Verifica claves previas. |
| C-004 no new deps | Yes | T001 | Solo stdlib. |
| C-005 scope limited | Yes | — | Alcance respetado. |

### Charter Alignment Issues

Ninguna. El plan respeta los gates del charter (testing empírico, performance,
documentación sincronizada, límites de riesgo). No hay principios MUST
violados.

### Unmapped Tasks

Ninguna: las 8 subtareas (T001–T008) pertenecen a WP01 o WP02 y ambos tienen
`requirement_refs` registrados (10/10 FR mapeados).

### Metrics

- **Total requirements**: 20 (10 FR, 5 NFR, 5 C)
- **Total tasks**: 8 subtareas en 2 WPs
- **Coverage % (FR con ≥1 tarea)**: 100 % (10/10)
- **Coverage % (todas las categorías con verificación explícita)**: 75 % (15/20; NFR-001, NFR-002 sin tarea)
- **Ambiguity count**: 1 (I1)
- **Duplication count**: 0
- **Critical issues**: 0
- **High issues**: 2 (I1, I2)
- **Medium issues**: 4 (I3, C1, C2, A1)

## Next Actions

Hay hallazgos **HIGH**, por lo que el veredicto es **blocked**:

1. Resolver **I1** (fórmula `n` vs `n-1`) antes de implementar: es el criterio
   de aceptación central y cambia los valores esperados.
2. Corregir **I2**: los valores de referencia de `ejemplo4.txt` deben ser
   exactos o la tolerancia debe relajarse de forma explícita; de lo contrario
   `T004` falla.
3. Recomendado antes de `/implement`: corregir **I3**, añadir verificación de
   **C1**/**C2** y versionar los artefactos **A1**.

Comandos sugeridos:

- Ajustar la spec con `/spec-kitty.specify` (refinamiento de FR-001/SC-001).
- Ajustar arquitectura/plan con `/plan` si cambia la fórmula.
- Editar `tasks.md`/WP01 para la tolerancia y las pruebas de NFR.
- Versionar los artefactos de planificación de la misión.

## Remediation Offer

¿Quieres que aborde estos hallazgos antes de pasar a implementación? Puedo
proponer ediciones concretas para los que elijas (por ejemplo, decidir la
fórmula de tasa, corregir los valores de referencia y añadir las pruebas de
NFR-001/NFR-002), sin aplicar cambios hasta que lo apruebes.
