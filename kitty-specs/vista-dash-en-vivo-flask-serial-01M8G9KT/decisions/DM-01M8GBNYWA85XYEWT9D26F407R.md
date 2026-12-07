# Decision Moment `01M8GBNYWA85XYEWT9D26F407R`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `plan`
- **Slot key:** `plan.scope.iq_vs_amplitude`
- **Input key:** `iq_vs_amplitude`
- **Status:** `resolved`
- **Created:** `2026-11-28T05:57:34.731027+00:00`
- **Resolved:** `2026-11-28T05:58:50.649932+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

La spec exige I/Q complejo, pero propones usar amplitudes (n_frames × n_subcarriers). ¿Cómo procedemos?

## Options

- Mantener I/Q complejo y exponer CsiWindowSnapshot.subcarriers a la vista
- Enmendar la spec a amplitudes crudas y usar CsiWindowSnapshot.amplitudes directamente
- Mostrar ambos: I/Q complejo y amplitudes derivadas
- Otro (describirlo)

## Final answer

Mostrar ambos: el vector I/Q complejo parseado y la amplitud cruda derivada de ese mismo vector (n_frames × n_subcarriers). La spec debe ampliarse explícitamente antes de continuar el plan.

## Rationale

_(none)_

## Change log

- `2026-11-28T05:57:34.731027+00:00` — opened
- `2026-11-28T05:58:50.649932+00:00` — resolved (final_answer="Mostrar ambos: el vector I/Q complejo parseado y la amplitud cruda derivada de ese mismo vector (n_frames × n_subcarriers). La spec debe ampliarse explícitamente antes de continuar el plan.")
