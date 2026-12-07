# Decision Moment `01M8GBTG2RA8K8YQ1Q1WNT67JY`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `plan`
- **Slot key:** `plan.architecture.view_data_access`
- **Input key:** `view_data_access`
- **Status:** `resolved`
- **Created:** `2026-11-28T06:00:03.416227+00:00`
- **Resolved:** `2026-11-28T06:01:42.320020+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

Con I/Q y amplitudes confirmados, ¿cómo debe acceder src/flask_serial/views/ a CsiWindowSnapshot?

## Options

- Extender /api/latest con subcarriers y que views lo consuma
- Proveedor interno en views que lee el estado en memoria y entrega ambos sin HTTP
- Nuevo endpoint /views/latest bajo views que devuelva ambos
- Otro (describirlo)

## Final answer

No modificar /api/latest. Crear un nuevo endpoint /views/latest bajo src/flask_serial/views/ que devuelva el vector I/Q complejo y la amplitud cruda derivada desde CsiWindowSnapshot.

## Rationale

_(none)_

## Change log

- `2026-11-28T06:00:03.416227+00:00` — opened
- `2026-11-28T06:01:42.320020+00:00` — resolved (final_answer="No modificar /api/latest. Crear un nuevo endpoint /views/latest bajo src/flask_serial/views/ que devuelva el vector I/Q complejo y la amplitud cruda derivada desde CsiWindowSnapshot.")
