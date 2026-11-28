# Decision Moment `01M8GBXSD3YJKFZKNBTCXRZ1T2`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `plan`
- **Slot key:** `plan.architecture.view_rendering`
- **Input key:** `view_rendering`
- **Status:** `resolved`
- **Created:** `2026-11-28T06:01:51.267249+00:00`
- **Resolved:** `2026-11-28T06:06:18.264476+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

¿Cómo debe renderizarse la vista dentro de la aplicación Flask existente?

## Options

- App Dash montada en Flask bajo /views/, con polling a /views/latest y heatmap
- Template Jinja + JavaScript propio con polling a /views/latest, sin Dash
- App Dash independiente en otro proceso/puerto consultando /views/latest
- Otro (describirlo)

## Final answer

Renderizar con una aplicación Dash independiente, ejecutada en otro proceso/puerto, que consulta /views/latest de la app Flask. Requiere habilitar acceso cross-origin controlado para el origen local de Dash.

## Rationale

_(none)_

## Change log

- `2026-11-28T06:01:51.267249+00:00` — opened
- `2026-11-28T06:06:18.264476+00:00` — resolved (final_answer="Renderizar con una aplicación Dash independiente, ejecutada en otro proceso/puerto, que consulta /views/latest de la app Flask. Requiere habilitar acceso cross-origin controlado para el origen local de Dash.")
