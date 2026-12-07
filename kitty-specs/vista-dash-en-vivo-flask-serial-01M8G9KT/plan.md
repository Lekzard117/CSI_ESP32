# Implementation Plan: Vista en vivo de vectores I/Q CSI

**Branch**: `feat/vista-dash-en-vivo-flask-serial` | **Date**: 2026-11-28 | **Spec**: [spec.md](./spec.md)  
**Input**: Feature specification from `/kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/spec.md`  
**User plan input**: "considera un directorio diferenciado dentro de /flask_serial para la implementacion de vistas"

## Summary

Implementar una vista web en vivo que consuma el estado CSI ya capturado por `flask_serial`, sin alterar el pipeline ni `/api/latest`. La captura `AcquisitionWorker → CsiWindow` produces `CsiWindowSnapshot`; un proveedor ubicado en `src/flask_serial/views/` traduce ese snapshot a un DTO con I/Q complejo y amplitud cruda; un Blueprint expone `/views/latest`; y una aplicación Dash independiente consulta ese endpoint y renderiza heatmap de amplitudes y vista de componentes I/Q. El diseño preserva el último vector válido y hace explícita su antigüedad cuando no hay frames nuevos o cambia la calibración.

```mermaid
flowchart LR
    A[AcquisitionWorker] --> B[CsiWindow]
    B --> C[views.source: ViewSnapshot]
    C --> D[/views/latest]
    D --> E[Dash process :8050]
    E --> F[Heatmap de amplitudes]
    E --> G[Vista I/Q por subportadora]
```

## Technical Context

**Language/Version**: Python 3.11+ (`requires-python = ">=3.11"`; entorno local observado en 3.13)  
**Primary Dependencies**: Flask (existente), NumPy (existente), `dash>=2.14`, `plotly>=5.18`, `flask-cors>=4.0`  
**Storage**: N/A — no se persiste nada nuevo; se usa el estado en memoria de `CsiWindow`  
**Testing**: pytest (existente en `pyproject.toml` dev extras); pruebas unitarias del proveedor, contrato HTTP del endpoint y smoke test del layout Dash con `pyserial` stub  
**Target Platform**: Linux de borde con ESP32 receptor conectado por UART; desarrollo local sin despliegue a producción  
**Project Type**: web (backend Flask existente + proceso Dash independiente)  
**Performance Goals**: frescura ≤ 2 s desde que el snapshot está disponible (NFR-001); hasta 10 actualizaciones/s legibles (NFR-002); sin interrumpir la captura más de 1 s (NFR-005)  
**Constraints**: no modificar `/api/latest`; sin AGC/Hampel/SSNR en la vista; CORS restringido al origen local de Dash; solo magnitud cruda |I+jQ| como derivación permitida (FR-009)  
**Scale/Scope**: un puerto CSI activo por defecto (`/dev/ttyUSB0`), ventana de ~100 frames × 53 subportadoras, un administrador visualizando; extensible a texto serial crudo como fuente futura (C-003)

## Charter Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Testing Standards**: el charter indica verificaciones empíricas y sin framework formal; se respeta usando pytest como verificación local ligera sin introducir una política de gates automatizados nueva.
- **Quality Gates**: no hay gates automatizados definidos; la calidad se evalúa por correctitud funcional y plausibilidad de los datos. Este plan no inventa un gate de CI.
- **Performance Benchmarks**: alineado con captura en tiempo real y sin bufferización excesiva; NFR-001/002/005 traducen ese mandato a umbrales observables.
- **Branch Strategy**: el charter dice "por definir"; la rama se fijó en `/spec-kitty.specify` como `feat/vista-dash-en-vivo-flask-serial` y fue confirmada por el usuario sin PR-bound.
- **Deployment Constraints**: servidor Flask en computadora de borde con UART; el proceso Dash independiente se ejecuta en la misma máquina, no en producción.
- **Directivas activas**: DIR-001 (límites de riesgo académico) respetada; DIR-002 (documentación sincronizada) cubierta por `quickstart.md` y los contratos.
- **Nota de desviación**: el charter menciona filtros Butterworth/Savitzky-Golay de una fase anterior, pero `objectives.md` y la spec vigente los excluyen. La spec manda; no se propaga ese texto al diseño.

**Result**: PASS — sin violaciones que requieran Complexity Tracking.

## Project Structure

### Documentation (this mission)

```
kitty-specs/vista-dash-en-vivo-flask-serial-01M8G9KT/
├── plan.md                 # This file (/spec-kitty.plan output)
├── research.md             # Phase 0 output
├── data-model.md           # Phase 1 output
├── quickstart.md           # Phase 1 output
├── contracts/              # Phase 1 output
│   ├── views-latest.openapi.yaml
│   ├── view-snapshot.schema.json
│   └── dash-polling.md
└── tasks.md                # Phase 2 output (/spec-kitty.tasks - NOT created by /spec-kitty.plan)
```

### Source Code (repository root)

```
src/
├── wsgi.py                         # Flask app existente (no se modifica)
└── flask_serial/
    ├── __init__.py                 # create_app() existente; registrar views.bp aquí
    ├── state.py                    # AppState / app_state existentes (solo lectura)
    ├── csi_window.py               # CsiWindowSnapshot existente (fuente de datos)
    ├── routes/                     # Rutas HTTP existentes (/api/*) — sin cambios
    └── views/                      # NUEVO: directorio diferenciado para vistas
        ├── __init__.py
        ├── source.py               # ViewSource protocol + CsiWindowViewSource
        ├── models.py               # ViewSnapshot DTO y FreshnessStatus
        ├── routes.py               # Blueprint /views con GET /latest
        ├── dash_app.py             # create_dash_app() y layout/callbacks
        └── runner.py               # entrypoint del proceso Dash independiente

tests/
├── test_parser.py                  # existente
├── test_pipeline.py                # existente
├── test_reader.py                  # existente
└── views/
    ├── test_source.py              # NUEVO: DTO, frescura, último válido
    ├── test_routes.py              # NUEVO: contrato /views/latest
    └── test_dash_layout.py         # NUEVO: smoke del layout y callback
```

**Structure Decision**: se adopta `src/flask_serial/views/` como directorio diferenciado solicitado. Las rutas `/api/*` existentes quedan intactas; el único nuevo contrato HTTP es `/views/latest`. El proceso Dash se ejecuta por separado y no se monta dentro de `create_app()`.

## Complexity Tracking

No hay violaciones de charter ni decisiones que requieran justificación adicional.

## Implementation Concern Map

> **Note**: Implementation concerns are NOT work packages and are NOT executable units. `/spec-kitty.tasks` translates these into executable WPs.

### IC-01 — Proveedor de vista desacoplado

- **Purpose**: traducir `CsiWindowSnapshot` a un DTO con I/Q complejo y amplitud cruda, detrás de una interfaz que permita futuras fuentes sin tocar el renderizado.
- **Relevant requirements**: FR-001, FR-005, FR-009, C-003
- **Affected surfaces**: `src/flask_serial/views/source.py`, `src/flask_serial/views/models.py`
- **Sequencing/depends-on**: none
- **Risks**: `CsiWindowSnapshot.subcarriers` es `complex64`; JSON no soporta complejos, por eso el DTO debe separar `real`/`imag`. La amplitud debe derivarse del mismo vector, no del pipeline.

### IC-02 — Contrato HTTP `/views/latest`

- **Purpose**: exponer el snapshot de vista con estado de frescura sin modificar `/api/latest`.
- **Relevant requirements**: FR-003, FR-004, FR-006, FR-007, FR-008
- **Affected surfaces**: `src/flask_serial/views/routes.py`, `src/flask_serial/__init__.py`, `contracts/`
- **Sequencing/depends-on**: IC-01
- **Risks**: ventana incompleta (`warming_up`) y puerto desconocido deben responder con un payload estructurado, no con un 500; CORS debe limitarse al origen Dash local.

### IC-03 — Proceso Dash independiente

- **Purpose**: renderizar heatmap de amplitudes y vista I/Q con polling, conservando el último payload válido y mostrando su antigüedad.
- **Relevant requirements**: FR-002, FR-003, FR-004, FR-005, NFR-001, NFR-002
- **Affected surfaces**: `src/flask_serial/views/dash_app.py`, `src/flask_serial/views/runner.py`
- **Sequencing/depends-on**: IC-02
- **Risks**: dos procesos implican configuración de puertos y CORS; un fallo de red no debe borrar la última vista válida.

### IC-04 — Verificación y documentación operativa

- **Purpose**: cubrir proveedor, contrato HTTP y smoke de la vista, y dejar instrucciones reproducible sin hardware.
- **Relevant requirements**: NFR-003, NFR-005, DIR-002
- **Affected surfaces**: `tests/views/`, `quickstart.md`, `research.md`
- **Sequencing/depends-on**: IC-01, IC-02, IC-03
- **Risks**: `pyserial` no está instalado en el entorno de prueba; los tests deben usar un stub como ya se hizo con `test_parser.py`.

## Re-check after Phase 1

Charter Check permanence confirmada tras el diseño: no se introducen gates nuevos, no se despliega a producción y la documentación operativa se actualiza en `quickstart.md`. El cambio de alcance a "mostrar ambos" fue resuelto en `research.md` y reflejado en `spec.md` (FR-009) antes de diseñar los contratos.
