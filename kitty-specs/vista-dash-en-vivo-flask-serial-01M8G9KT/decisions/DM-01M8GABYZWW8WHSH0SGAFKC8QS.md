# Decision Moment `01M8GABYZWW8WHSH0SGAFKC8QS`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `specify`
- **Slot key:** `specify.scenarios.stale_stream`
- **Input key:** `stale_stream_behavior`
- **Status:** `resolved`
- **Created:** `2026-11-28T05:34:38.588351+00:00`
- **Resolved:** `2026-11-28T05:35:15.943990+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

¿Qué debe hacer la vista cuando no llegan frames nuevos, el flujo se detiene o cambia el puerto/calibración durante la sesión?

## Options

- Mantener el último vector válido y mostrar claramente su antigüedad/estado desactualizado
- Vaciar la vista y mostrar un error explícito sin reconectar automáticamente
- Reconectar automáticamente y reanudar la actualización sin intervención
- Otro (describirlo)

## Final answer

Ante ausencia de frames nuevos, detención del flujo o cambio de puerto/calibración, la vista conserva el último vector I/Q válido y muestra explícitamente su antigüedad/estado desactualizado; no lo reemplaza por un valor inventado ni vacía la pantalla.

## Rationale

_(none)_

## Change log

- `2026-11-28T05:34:38.588351+00:00` — opened
- `2026-11-28T05:35:15.943990+00:00` — resolved (final_answer="Ante ausencia de frames nuevos, detención del flujo o cambio de puerto/calibración, la vista conserva el último vector I/Q válido y muestra explícitamente su antigüedad/estado desactualizado; no lo reemplaza por un valor inventado ni vacía la pantalla.")
