---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: vista-dash-en-vivo-flask-serial-01M8G9KT
mission_id: 01M8G9KTJ56B5DD0DFNKKEVBWY
generated_at: '2026-11-28T06:28:03.928116+00:00'
analyzer_agent: opencode
input_artifacts:
  spec.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md
    sha256: ff8b867e85e43f1855118363f898ebb8eb7a4646c9358d427b8ee018d8db709c
  plan.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md
    sha256: f8ce65f2d0ea90537a5b4506f9eb8949feaf146325e3489f38a62021640941b0
  tasks.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/tasks.md
    sha256: 8e30ae15ea6a85f3534b246a32afd13b299a15ba17b2437497d4d59aadf1a3b1
  charter:
    path: .kittify/charter/charter.md
    sha256: 87fdf612bf95a4782a5ba786713205a51039936b6f61ceb4fb4495c6c238bb8b
verdict: blocked
issue_counts:
  medium: 4
  high: 1
  critical: 0
  low: 2
  info: 0
findings:
- id: A1
  severity: high
  category: inconsistency
  summary: La promesa de I/Q pre-calibración no puede garantizarse si compensate_agc=True aguas arriba.
- id: A2
  severity: medium
  category: coverage
  summary: NFR-002 exige hasta 10 actualizaciones/s, pero el polling por defecto es 500 ms y la prueba solo verifica ese valor.
- id: A3
  severity: medium
  category: coverage
  summary: NFR-005 no tiene verificación empírica de no interferencia, aunque el charter exige verificaciones empíricas.
- id: A4
  severity: medium
  category: ambiguity
  summary: WP01 T003 habla de conservar 'datos previos' en el proveedor, pero el proveedor es stateless y la caché es del cliente.
- id: A5
  severity: medium
  category: coverage
  summary: SC-003 (9/10 sesiones de calibración) no tiene una verificación planificada.
- id: A6
  severity: low
  category: ambiguity
  summary: WP03 T016 parece no permitir selectores de solo lectura, pero T012 ya introduce un frame-selector.
- id: A7
  severity: low
  category: ambiguity
  summary: La descripción del 404 en views-latest.openapi.yaml contradice el comportamiento no_data en 200.
---

## Specification Analysis Report

| ID | Category | Severity | Location(s) | Summary | Recommendation |
|----|----------|----------|-------------|---------|----------------|
| A1 | Inconsistency | HIGH | `spec.md:L8,L105-L108,L123`; `plan.md:L20,L108`; `research.md:L20` | La spec define el vector I/Q como previo a cualquier calibración y NFR-004 promete que cambios de calibración no alteran lo mostrado, pero la fuente es `CsiWindowSnapshot.subcarriers`, producido por `CsiFrame.from_csi_data()` que aplica AGC cuando `compensate_agc=True`. El plan solo observa que el default es `False`; no lo garantiza. | Antes de implementar, fijar y verificar `compensate_agc=False` para la ruta de vista, o enmendar la spec para decir "snapshot tal como se publica" en lugar de "pre-calibración". Si se cambia el requisito, volver a `/spec-kitty.specify`. |
| A2 | Coverage | MEDIUM | `spec.md:L106`; `plan.md:L29`; `WP03:T013,T018`; `contracts/dash-polling.md:L10` | NFR-002 exige legibilidad con hasta 10 actualizaciones/s, pero el intervalo por defecto es 500 ms (2/s) y la única prueba verifica ese valor por defecto. | Añadir un caso de prueba con `CSI_VIEW_POLL_MS=100` que verifique estabilidad de componentes y conservación de caché; documentar 100 ms como límite superior soportado. |
| A3 | Coverage | MEDIUM | `spec.md:L109`; `.kittify/charter/charter.md:L9-L14`; `WP04:T020` | NFR-005 promete no retrasar la captura más de 1 s, pero la verificación se limita a ejecutar pytest y confirmar que no se abre un puerto serial. El charter pide verificaciones empíricas. | Registrar una comprobación manual/empírica en `quickstart.md` (comparar captura con y sin vista abierta) o añadir una prueba de tiempo con stub que mida el coste del endpoint. |
| A4 | Ambiguity | MEDIUM | `WP01:T003`; `data-model.md:L39-L47` | T003 indica que ante dimensiones malformadas se puede devolver `stale` si "any prior data can be represented", pero `CsiWindowViewSource` es stateless; la conservación del último válido ocurre en `LastValidCache` del cliente. | Reescribir T003: anomalías de dimensión producen `no_data` con warning `lag_mismatch` en el servidor; `stale` se reserva para antigüedad > 2 s y la retención la hace el callback Dash. |
| A5 | Coverage | MEDIUM | `spec.md:L135`; `tasks.md:Requirement Coverage Summary` | SC-003 depende de que el administrador confirme visualmente estabilidad en 9 de 10 sesiones, pero ningún WP define cómo registrar esa evidencia. | Documentar SC-003 como validación manual en `quickstart.md` y pedal WP05 con una checklist de sesión, sin convertirla en gate automático. |
| A6 | Ambiguity | LOW | `WP03:T012,T016` | T012 crea `dcc.Dropdown(id="frame-selector")` como selector de solo lectura, mientras la nota de T016 dice que una refactorización futura que necesite un selector de solo lectura debe añadirlo a la lista permitida. | Aclarar que el frame-selector actual está permitido y que la lista prohibida se refiere solo a controles de adquisición. |
| A7 | Ambiguity | LOW | `contracts/views-latest.openapi.yaml:L25-L30` | La descripción del 404 dice "Puerto desconocido", pero la misma línea indica que un puerto desconocido se reporta como `status=no_data` con 200. | Reformular: "404 solo para `port` vacío o inválido; puerto sin window se reporta como 200/no_data". |

**Coverage Summary Table:**

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 mostrar I/Q parseado | Sí | T001,T002,T011,T012,T013 | Cubierto; revisar A1 para fidelidad pre-calibración. |
| FR-002 ventana temporal | Sí | T011,T012,T013,T017 | Cubierto. |
| FR-003 conservar último válido | Sí | T006,T013,T017,T019 | Cubierto; A4 pide precisar responsabilidad servidor/cliente. |
| FR-004 indicar antigüedad | Sí | T006,T013,T018,T019 | Cubierto. |
| FR-005 identificar subportadora/I/Q | Sí | T001,T004,T012,T015 | Cubierto. |
| FR-006 no alterar señal | Sí | T001,T002,T006,T016 | Cubierto en diseño; A1 abre riesgo aguas arriba. |
| FR-007 sin control de adquisición | Sí | T006,T010,T016,T019 | Cubierto; A6 es wording. |
| FR-008 ausencia inicial | Sí | T006,T009,T019 | Cubierto. |
| FR-009 amplitud cruda derivada | Sí | T001,T002,T012,T015 | Cubierto. |
| NFR-001 frescura ≤ 2 s | Sí | T013,T018 | Cubierto. |
| NFR-002 10 actualizaciones/s | Sí | T013,T018 | Cubierto superficialmente; ver A2. |
| NFR-003 sin datos sintéticos | Sí | T009,T017,T019 | Cubierto. |
| NFR-004 independencia de calibración | Sí | T001,T005,T021,T023 | Cubierto como documentación; ver A1. |
| NFR-005 no interferencia | Sí | T020 | Cubierto solo por ejecución de tests; ver A3. |

**Charter Alignment Issues:**
- No hay violación CRITICAL del charter. El plan respeta "sin framework de testing formal" usando pytest como verificación ligera y no introduce gates de CI.
- Se registra una tensión MEDIUM con el estándar de verificación empírica del charter en A3.

**Unmapped Tasks:**
- Ninguno. Los 23 subtasks aparecen en exactamente un WP y todos los WPs tienen `requirement_refs`.

**Metrics:**
- Total Requirements: 14 (9 FR + 5 NFR)
- Total Tasks: 23
- Coverage %: 100
- Ambiguity Count: 3
- Duplication Count: 0
- Critical Issues Count: 0

**Next Actions:**
-Resolver A1 antes de `/spec-kitty.implement`: fijar `compensate_agc=False` en la ruta de vista o enmendar la spec con `/spec-kitty.specify`.
- Tratar A2, A3, A4 y A5 con ediciones manuales de `tasks.md`/`quickstart.md`/WP prompts; no hace falta regenerar todos los artefactos si no cambia el alcance.
- A6 y A7 son mejoras de redacción que pueden aplicarse junto con WP05.
- Comando sugerido tras resolver hallazgos: `/spec-kitty.analyze --mission vista-dash-en-vivo-flask-serial-01M8G9KT` para regenerar el reporte, y después `/spec-kitty.implement --mission vista-dash-en-vivo-flask-serial-01M8G9KT`.

**Offer Remediation**
Should all of these findings be addressed before moving on to implementation? I can suggest concrete remediation edits for the findings you want to resolve. No edits were applied by `/analyze` beyond persisting this report.
