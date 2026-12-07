---
schema_version: 1
artifact_type: spec-kitty.analysis-report
command: /spec-kitty.analyze
mission_slug: vista-dash-en-vivo-flask-serial-01M8G9KT
mission_id: 01M8G9KTJ56B5DD0DFNKKEVBWY
generated_at: '2026-11-30T00:00:00.000000+00:00'
analyzer_agent: opencode
input_artifacts:
  spec.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md
    sha256: a6aff2deb3e41a63872a1a1a7b5ae930b173c2da1793e364c1e2f3a8e574a3db
  plan.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/plan.md
    sha256: f8ce65f2d0ea90537a5b4506f9eb8949feaf146325e3489f38a62021640941b0
  tasks.md:
    path: kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/tasks.md
    sha256: a7651e3c9b954dbfeb9baa90e481bcd9b6fd5c078ab735cc0c098996160fc1ac
  charter:
    path: .kittify/charter/charter.yaml
    sha256: 65762e61cbae7c18c0426613b760baeb2cf64f8568bdc0490db507ecb0ebfe7e
verdict: ready
issue_counts:
  medium: 0
  low: 2
  high: 0
  critical: 0
  info: 0
findings:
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
| A6 | Ambiguity | LOW | `WP03:T012,T016` | T012 crea `dcc.Dropdown(id="frame-selector")` como selector de solo lectura, mientras la nota de T016 dice que una refactorización futura que necesite un selector de solo lectura debe añadirlo a la lista permitida. | Aclarar que el frame-selector actual está permitido y que la lista prohibida se refiere solo a controles de adquisición. |
| A7 | Ambiguity | LOW | `contracts/views-latest.openapi.yaml:L25-L30` | La descripción del 404 dice "Puerto desconocido", pero la misma línea indica que un puerto desconocido se reporta como `status=no_data` con 200. | Reformular: "404 solo para `port` vacío o inválido; puerto sin window se reporta como 200/no_data". |

**Resolved since previous analysis:**
- A1 (HIGH): `spec.md`, `research.md` y `WP01` definen el vector como la instantánea publicada, con compensación AGC en `1` o `0`, sin que la vista aplique calibración propia.
- A2 (MEDIUM): `WP03:T013` documenta 100 ms como límite de NFR-002 y `WP04:T018` añade la prueba con `CSI_VIEW_POLL_MS=100` y verificación de caché sin valores sintéticos.
- A3 (MEDIUM): `WP04:T020` añade una comprobación empírica de no interferencia con timings y conteo de frames; `quickstart.md` incorpora la comparación de 30 s con/sin Dash.
- A4 (MEDIUM): `WP01:T003` y `T005` ahora definen `stale` solo por antigüedad > 2 s, `no_data`/`lag_mismatch` para dimensiones malformadas, y dejan la retención explícitamente en `LastValidCache` del cliente.
- A5 (MEDIUM): `quickstart.md` y `WP05:T021` incorporan la checklist manual de SC-003 con registro de 9 de 10 sesiones, sin convertirla en gate automático.

**Coverage Summary Table:**

| Requirement Key | Has Task? | Task IDs | Notes |
|-----------------|-----------|----------|-------|
| FR-001 mostrar I/Q parseado | Sí | T001,T002,T011,T012,T013 | Cubierto; la vista observa la instantánea publicada. |
| FR-002 ventana temporal | Sí | T011,T012,T013,T017 | Cubierto. |
| FR-003 conservar último válido | Sí | T006,T013,T017,T019 | Cubierto; A4 resuelto: servidor stateless, caché en cliente. |
| FR-004 indicar antigüedad | Sí | T006,T013,T018,T019 | Cubierto. |
| FR-005 identificar subportadora/I/Q | Sí | T001,T004,T012,T015 | Cubierto. |
| FR-006 no alterar señal | Sí | T001,T002,T006,T016 | Cubierto: la vista no aplica calibración ni transformación. |
| FR-007 sin control de adquisición | Sí | T006,T010,T016,T019 | Cubierto. |
| FR-008 ausencia inicial | Sí | T006,T009,T019 | Cubierto. |
| FR-009 amplitud cruda derivada | Sí | T001,T002,T012,T015 | Cubierto. |
| NFR-001 frescura ≤ 2 s | Sí | T013,T018 | Cubierto. |
| NFR-002 10 actualizaciones/s | Sí | T013,T018 | Cubierto: caso límite de 100 ms añadido. |
| NFR-003 sin datos sintéticos | Sí | T009,T017,T019 | Cubierto. |
| NFR-004 independencia de calibración | Sí | T001,T005,T021,T023 | Cubierto: AGC `1` o `0` no cambia el contrato observado. |
| NFR-005 no interferencia | Sí | T020 | Cubierto con verificación empírica planificada. |

**Charter Alignment Issues:**
- No hay violación CRITICAL del charter.
- La tensión previa con la verificación empírica del charter quedó resuelta en A3.

**Unmapped Tasks:**
- Ninguno. Los 23 subtasks aparecen en exactamente un WP y todos los WPs tienen `requirement_refs`.

**Metrics:**
- Total Requirements: 14 (9 FR + 5 NFR)
- Total Tasks: 23
- Coverage %: 100
- Ambiguity Count: 2
- Duplication Count: 0
- Critical Issues Count: 0

**Next Actions:**
- A6 y A7 son mejoras de redacción no bloqueantes, asignables a WP05.
- Comando sugerido: `/spec-kitty.implement --mission vista-dash-en-vivo-flask-serial-01M8G9KT`.

**Offer Remediation**
Los hallazgos bloqueantes y de cobertura ya están resueltos. Solo quedan dos ambigüedades LOW de redacción. No se aplicaron ediciones de código durante el análisis.
