# Work Packages — Vista en vivo de vectores I/Q CSI

**Branch**: `feat/vista-dash-en-vivo-flask-serial` | **Date**: 2026-11-28 | **Plan**: [plan.md](./plan.md)  
**Mission**: `vista-dash-en-vivo-flask-serial-01M8G9KT` | **Runtime timestamp**: `2026-11-28T06:15:57Z`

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
| T001 | Create `src/flask_serial/views/` package and `ViewSnapshot` DTO | WP01 | [P] |
| T002 | Implement `ViewSource` protocol and `CsiWindowViewSource` mapping | WP01 | |
| T003 | Implement freshness classification and local warnings | WP01 | |
| T004 | Test provider happy path, `no_data` and `warming_up` | WP01 | [P] |
| T005 | Test malformed dimensions, `stale` and future-source seam | WP01 | [P] |
| T006 | Implement `GET /views/latest` blueprint with injectable source | WP02 | |
| T007 | Register blueprint and configure local-only CORS in `create_app()` | WP02 | |
| T008 | Add `dash`, `plotly` and `flask-cors` to `pyproject.toml` | WP02 | [P] |
| T009 | Test `/views/latest` JSON contract and status payloads | WP02 | [P] |
| T010 | Regression test: `/api/latest` unchanged and no acquisition endpoints | WP02 | [P] |
| T011 | Implement minimal `ViewSnapshot` payload validation | WP03 | [P] |
| T012 | Implement Dash layout: interval, heatmap, I/Q figure, status indicator | WP03 | |
| T013 | Implement polling callback with `LastValidCache` retention | WP03 | |
| T014 | Implement `runner.py` independent-process entrypoint | WP03 | [P] |
| T015 | Smoke-test Dash layout and callback with fake HTTP responses | WP03 | [P] |
| T016 | Assert no acquisition controls and no processing in the layout | WP03 | [P] |
| T017 | Add end-to-end wiring test from fake window to Dash callback | WP04 | |
| T018 | Test freshness ≤ 2 s and transition to `stale` | WP04 | [P] |
| T019 | Test no synthetic data and cache survival on error states | WP04 | [P] |
| T020 | Execute full `tests/views` suite and record outcome | WP04 | |
| T021 | Update `quickstart.md` with exact env vars and two-process commands | WP05 | [P] |
| T022 | Update `contracts/dash-polling.md` with env names and no-control guarantee | WP05 | [P] |
| T023 | Clarify serial-port vs Dash-port naming in `data-model.md` | WP05 | [P] |

`[P]` marks parallelism *within* a package across different files/concerns. WP01 has no dependencies; WP02 depends on WP01; WP03 depends on WP02; WP04 depends on WP03; WP05 depends on WP04.

## Work Packages

---

### WP01: View Data Foundation

**Goal**: Crear el directorio diferenciado `src/flask_serial/views/` con el DTO inmutable `ViewSnapshot`, el protocolo `ViewSource` y el adaptador `CsiWindowViewSource`, sin tocar el pipeline ni `/api/latest`.

**Priority**: HIGH — base de todos los demás WPs.

**Dependencies**: None.

**Independent Test**: `pytest tests/views/test_source.py -q` pasa con SNR simulado; verifica I/Q separado en `real`/`imag`, amplitud cruda derivada y estados `no_data`/`warming_up`/`ok`/`stale`.

**Prompt file**: `tasks/WP01-view-data-foundation.md`

**Estimated prompt size**: ~292 lines

**Subtask count**: 5

#### Included Subtasks

T001 Create `src/flask_serial/views/` package and `ViewSnapshot` DTO (WP01)  
T002 Implement `ViewSource` protocol and `CsiWindowViewSource` mapping (WP01)  
T003 Implement freshness classification and local warnings (WP01)  
T004 Test provider happy path, `no_data` and `warming_up` (WP01)  
T005 Test malformed dimensions, `stale` and future-source seam (WP01)

#### Implementation Sketch

1. Crear `src/flask_serial/views/__init__.py`, `models.py` y `source.py`.
2. Definir `FreshnessStatus(str, Enum)` con `no_data`, `warming_up`, `ok`, `stale`.
3. Definir `ViewSnapshot` como `@dataclass(frozen=True)` con `to_dict()` que produzca exactamente el contrato JSON.
4. Definir `ViewSource(Protocol)` con `get_snapshot(port: str) -> ViewSnapshot`.
5. Implementar `CsiWindowViewSource` usando `flask_serial.state.app_state.get_window(port)` y `window.snapshot()`.
6. Derivar `iq.real`, `iq.imag` y `amplitudes` de `snapshot.subcarriers` con NumPy; nunca de `pipeline`/`processing`.
7. Clasificar frescura con `age_seconds > 2` y marcar `warnings` ante dimensiones inconsistentes.
8. Crear `tests/views/__init__.py` y `tests/views/test_source.py` con stubs que no requieran `pyserial`.

#### Parallel Opportunities

- T001 y T008 (en WP02) pueden ejecutarse en paralelo porque tocan árboles distintos.
- T004 y T005 pueden escribirse en paralelo desde el mismo contrato, pero deben fusionarse en un único archivo sin conflictos.

#### Dependencies

- Ninguna. Este WP es la base del proveedor.

#### Risks

- `CsiWindowSnapshot.subcarriers` es `complex64`; JSON no soporta complejos. Separar `real`/`imag` es obligatorio.
- La amplitud debe derivarse del mismo vector, no de `CsiFrame.amplitude` ni del pipeline, para cumplir FR-009/NFR-004.
- `app_state` puede no estar inicializado en tests; el source debe degradar a `no_data`, no lanzar excepción.

---

### WP02: View HTTP Contract

**Goal**: Exponer `GET /views/latest` desde `src/flask_serial/views/routes.py`, registrarlo en `create_app()` con CORS local restringido y demostrar que `/api/latest` permanece intacto.

**Priority**: HIGH — único contrato HTTP nuevo.

**Dependencies**: WP01.

**Independent Test**: `pytest tests/views/test_routes.py -q` pasa con un `ViewSource` falso inyectado; responde 200 con payload estructurado para `no_data`/`warming_up`/`ok`/`stale`.

**Prompt file**: `tasks/WP02-view-http-contract.md`

**Estimated prompt size**: ~267 lines

**Subtask count**: 5

#### Included Subtasks

T006 Implement `GET /views/latest` blueprint with injectable source (WP02)  
T007 Register blueprint and configure local-only CORS in `create_app()` (WP02)  
T008 Add `dash`, `plotly` and `flask-cors` to `pyproject.toml` (WP02)  
T009 Test `/views/latest` JSON contract and status payloads (WP02)  
T010 Regression test: `/api/latest` unchanged and no acquisition endpoints (WP02)

#### Implementation Sketch

1. Crear `views/routes.py` con `bp = Blueprint("views", __name__, url_prefix="/views")`.
2. Implementar `@bp.get("/latest")` leyendo `port` del query string, con default `/dev/ttyUSB0`.
3. Permitir inyección del source vía `app.config["CSI_VIEW_SOURCE"]` para tests; si no existe, usar `CsiWindowViewSource()`.
4. Responder siempre `200` con `ViewSnapshot.to_dict()` para estados válidos; `404` solo para `port` vacío/inválido.
5. Registrar `bp` en `flask_serial/__init__.py` sin editar `routes/processing.py`.
6. Configurar CORS solo para `http://localhost:<CSI_VIEW_PORT>` y `http://127.0.0.1:<CSI_VIEW_PORT>`, sin `*`.
7. Añadir dependencias de ejecución en `pyproject.toml`.
8. Escribir `test_routes.py` con `app.test_client()` y un source falso.

#### Parallel Opportunities

- T008 puede ejecutarse en paralelo con T006/T007 porque `pyproject.toml` no es tocado por otros WPs.
- T009 y T010 pueden redactarse en paralelo; ambas usan el mismo `test_client`.

#### Dependencies

- WP01 debe estar completo: `ViewSource` y `ViewSnapshot` son importados por el blueprint.

#### Risks

- Un puerto desconocido no debe provocar 500; debe convertirse en `status=no_data` con warning.
- `/api/latest` tiene consumidores existentes: cualquier cambio de forma rompe la compatibilidad.
- CORS comodín violaría el contrato local y la revisión de supply-chain.

---

### WP03: Independent Dash View

**Goal**: Implementar la aplicación Dash independiente que consulta `/views/latest`, conserva el último payload válido y muestra heatmap de amplitudes crudas, componentes I/Q y estado de frescura, sin controles de adquisición.

**Priority**: HIGH — entrega visible al administrador.

**Dependencies**: WP02.

**Independent Test**: `pytest tests/views/test_dash_layout.py -q` pasa con respuestas HTTP falsas; el layout no contiene botones de inicio/parada/reconfiguración y el callback conserva caché ante `stale` y errores de red.

**Prompt file**: `tasks/WP03-independent-dash-view.md`

**Estimated prompt size**: ~315 lines

**Subtask count**: 6

#### Included Subtasks

T011 Implement minimal `ViewSnapshot` payload validation (WP03)  
T012 Implement Dash layout: interval, heatmap, I/Q figure, status indicator (WP03)  
T013 Implement polling callback with `LastValidCache` retention (WP03)  
T014 Implement `runner.py` independent-process entrypoint (WP03)  
T015 Smoke-test Dash layout and callback with fake HTTP responses (WP03)  
T016 Assert no acquisition controls and no processing in the layout (WP03)

#### Implementation Sketch

1. Crear `views/validation.py` con validación estructural ligera del payload (claves, enum, shape, finitos, longitudes paralelas).
2. Crear `views/dash_app.py` con `create_dash_app()` y layout: `dcc.Interval`, `dash_table`/`dcc.Graph` para heatmap, `dcc.Graph` para I/Q y `html.Div` de estado.
3. Implementar `LastValidCache` como dataclass mutable interna del callback, con `snapshot`, `received_at` y `reason`.
4. Usar `urllib.request` para consultar `CSI_VIEW_API_URL/views/latest?port=<CSI_SERIAL_PORT>`; no añadir `requests`.
5. Implementar `runner.py` con `CSI_VIEW_API_URL`, `CSI_VIEW_PORT` (puerto Dash, default 8050) y `CSI_SERIAL_PORT` (puerto observado, default `/dev/ttyUSB0`).
6. Escribir `test_dash_layout.py` con `monkeypatch` sobre `urlopen`.

#### Parallel Opportunities

- T011, T014 y T016 pueden ejecutarse en paralelo sobre archivos distintos.
- T012 y T013 son secuenciales: el callback actualiza los componentes creados por el layout.

#### Dependencies

- WP02 expone `/views/latest` con el contrato validado.

#### Risks

- Dos procesos implican configuración cruzada de puertos; documentar la diferencia entre `CSI_VIEW_PORT` y `CSI_SERIAL_PORT`.
- Un error de red no debe borrar la última vista válida (FR-003/NFR-003).
- Cualquier derivación que no sea `abs(I+jQ)` violaría FR-006/FR-009.

---

### WP04: Integration Verification

**Goal**: Verificar de extremo a extremo que el estado simulado fluye desde `CsiWindow` hasta el callback Dash y que se cumplen frescura, conservación del último válido y no interferencia.

**Priority**: MEDIUM — cierre de riesgo funcional.

**Dependencies**: WP03.

**Independent Test**: `pytest tests/views -q` pasa con todos los archivos de los WPs anteriores más `test_integration.py`.

**Prompt file**: `tasks/WP04-integration-verification.md`

**Estimated prompt size**: ~235 lines

**Subtask count**: 4

#### Included Subtasks

T017 Add end-to-end wiring test from fake window to Dash callback (WP04)  
T018 Test freshness ≤ 2 s and transition to `stale` (WP04)  
T019 Test no synthetic data and cache survival on error states (WP04)  
T020 Execute full `tests/views` suite and record outcome (WP04)

#### Implementation Sketch

1. Crear `tests/views/test_integration.py` con fixtures locales: `CsiWindow` falso, `CsiWindowViewSource`, app Flask y callback Dash.
2. Verificar que el payload del endpoint coincide con el DTO esperado y que el callback consume exactamente ese payload.
3. Simular envejecimiento del timestamp para forzar `stale` y comprobar que se conserva el último vector.
4. Simular `no_data`, `warming_up` y excepción de red; comprobar que nunca aparecen ceros sintéticos.
5. Comprobar que el mapa de rutas sigue incluyendo `/api/latest` y no incluye rutas de control.
6. Ejecutar la suite completa y anotar el resultado en el Activity Log del WP.

#### Parallel Opportunities

- T018 y T019 pueden redactarse en paralelo porque usan escenarios distintos del mismo archivo.

#### Dependencies

- Solo WP03 completo; las dependencias anteriores ya están cubiertas por esa cadena.

#### Risks

- Los tests no deben depender de hardware serial real.
- El reloj del servidor y los timestamps del frame pueden tener deriva; usar tiempo controlado en fixtures.

---

### WP05: Operational Documentation Sync

**Goal**: Sincronizar documentación operativa con el comportamiento implementado: nombres de variables de entorno, arranque en dos procesos, garantía de solo observación y extensibilidad futura.

**Priority**: MEDIUM — cierre DIR-002.

**Dependencies**: WP04.

**Independent Test**: Un lector nuevo puede arrancar Flask y Dash siguiendo solo `quickstart.md` y no encuentra referencias a puertos ambiguos ni a controles de adquisición.

**Prompt file**: `tasks/WP05-operational-documentation-sync.md`

**Estimated prompt size**: ~212 lines

**Subtask count**: 3

#### Included Subtasks

T021 Update `quickstart.md` with exact env vars and two-process commands (WP05)  
T022 Update `contracts/dash-polling.md` with env names and no-control guarantee (WP05)  
T023 Clarify serial-port vs Dash-port naming in `data-model.md` (WP05)

#### Implementation Sketch

1. Revisar la implementación final de WP03 para confirmar nombres reales de variables.
2. Actualizar `quickstart.md` con `CSI_VIEW_API_URL`, `CSI_VIEW_PORT` (Dash) y `CSI_SERIAL_PORT` (observado).
3. Actualizar `contracts/dash-polling.md` con la distinción de puertos y la prohibición explícita de controles de adquisición.
4. Actualizar `data-model.md` para indicar que `port` en `ViewSnapshot` es el puerto serie observado, no el puerto HTTP de Dash.

#### Parallel Opportunities

- T021, T022 y T023 pueden ejecutarse en paralelo porque tocan archivos distintos.

#### Dependencies

- WP04 debe confirmar el comportamiento final antes de documentarlo.

#### Risks

- Documentar un nombre de variable incorrecto generaría confusión entre el puerto Dash y el puerto serie.
- No debe reintroducirse texto de procesamiento/calibración en la documentación.

## Dependency Graph

```
WP01 (View Data Foundation)
  └──> WP02 (View HTTP Contract)
         └──> WP03 (Independent Dash View)
                └──> WP04 (Integration Verification)
                       └──> WP05 (Operational Documentation Sync)
```

No hay dependencias cíclicas. Cada WP tiene un `owned_files` disjunto; `finalize-tasks` debe validar la propiedad antes de confirmar lanes.

## Requirement Coverage Summary

| WP | FRs / requisitos cubiertos |
|----|----------------------------|
| WP01 | FR-001, FR-005, FR-006, FR-009, C-003, NFR-004 |
| WP02 | FR-003, FR-004, FR-006, FR-007, FR-008, NFR-003 |
| WP03 | FR-001, FR-002, FR-003, FR-004, FR-005, FR-009, NFR-001, NFR-002 |
| WP04 | FR-002, FR-003, FR-004, NFR-003, NFR-005 |
| WP05 | C-003, NFR-004 |

Todos los FR-001..FR-009 quedan mapeados al menos una vez.

## Validation

- 23 subtasks asignados exactamente a un WP.
- 5 WPs con 5, 5, 6, 4 y 3 subtasks respectivamente; ninguno supera 10.
- Prompt size estimado: 292, 267, 315, 235 y 212 líneas (promedio 264); ninguno supera 700.
- Dependencies explícitas entre WPs.
- `owned_files` disjuntos por WP.
- FRs cubiertos según `spec.md` y `plan.md`.
- Cada WP tiene la sección `## ⚡ Do This First: Load Agent Profile`.
- No se crearon worktrees ni `tasks` en subdirectorios de estado.
