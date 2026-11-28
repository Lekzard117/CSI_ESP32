# Decision Moment `01M8GA37FHAP9KB3RZ0Q7N0TJG`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `specify`
- **Slot key:** `specify.domain.raw_iq_boundary`
- **Input key:** `raw_iq_boundary`
- **Status:** `resolved`
- **Created:** `2026-11-28T05:29:52.369816+00:00`
- **Resolved:** `2026-11-28T05:34:29.600164+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

¿Qué significa exactamente 'crudo/I/Q' para la vista: la línea serial ya parseada como vector complejo por frame, o la línea de texto serial sin parsear?

## Options

- Vector complejo I/Q por frame ya parseado, sin AGC/Hampel ni pipeline
- Línea de texto serial sin parsear, tal como sale del puerto
- Ambas: texto crudo y vector I/Q parseado
- Otro (describirlo)

## Final answer

La referencia de la vista es el vector complejo I/Q ya parseado que expone /api/latest, sin AGC/Hampel ni pipeline. El texto serial crudo tal como sale del puerto queda fuera de la implementación actual, pero debe considerarse en el diseño de la lógica de la vista como futura fuente auditable (extensibilidad, no Feature de esta misión).

## Rationale

_(none)_

## Change log

- `2026-11-28T05:29:52.369816+00:00` — opened
- `2026-11-28T05:34:29.600164+00:00` — resolved (final_answer="La referencia de la vista es el vector complejo I/Q ya parseado que expone /api/latest, sin AGC/Hampel ni pipeline. El texto serial crudo tal como sale del puerto queda fuera de la implementación actual, pero debe considerarse en el diseño de la lógica de la vista como futura fuente auditable (extensibilidad, no Feature de esta misión).")
