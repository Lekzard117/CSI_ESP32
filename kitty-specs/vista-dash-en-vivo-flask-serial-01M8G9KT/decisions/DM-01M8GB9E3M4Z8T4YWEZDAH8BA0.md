# Decision Moment `01M8GB9E3M4Z8T4YWEZDAH8BA0`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `plan`
- **Slot key:** `plan.architecture.iq_source`
- **Input key:** `iq_source`
- **Status:** `canceled`
- **Created:** `2026-11-28T05:50:44.340954+00:00`
- **Resolved:** `2026-11-28T05:57:26.287379+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

¿Cómo debe obtenerse el vector I/Q parseado para la vista, dado que /api/latest hoy expone amplitudes y metadatos pero no I/Q complejo?

## Options

- Extender /api/latest para incluir I/Q parseado y que el módulo de vistas lo consuma
- Crear un endpoint nuevo bajo el directorio de vistas que exponga I/Q sin tocar /api/latest
- Leer CsiWindowSnapshot.subcarriers directamente desde el estado en memoria del proceso, sin HTTP
- Otro (describirlo)

## Final answer

_(none)_

## Rationale

La propuesta de usar CsiWindowSnapshot.amplitudes cambia FR-001/NFR-004 de la spec confirmada (I/Q complejo). Debe resolverse como decisión de alcance antes de continuar el plan.

## Change log

- `2026-11-28T05:50:44.340954+00:00` — opened
- `2026-11-28T05:57:26.287379+00:00` — canceled
