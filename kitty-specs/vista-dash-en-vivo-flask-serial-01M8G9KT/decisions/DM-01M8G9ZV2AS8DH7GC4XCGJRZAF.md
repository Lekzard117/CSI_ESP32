# Decision Moment `01M8G9ZV2AS8DH7GC4XCGJRZAF`

- **Mission:** `vista-dash-en-vivo-flask-serial-01M8G9KT`
- **Origin flow:** `specify`
- **Slot key:** `specify.requirements.visible_data_scope`
- **Input key:** `visible_data_scope`
- **Status:** `resolved`
- **Created:** `2026-11-28T05:28:01.354776+00:00`
- **Resolved:** `2026-11-28T05:29:44.266412+00:00`
- **Opened by:** `cli`
- **Other answer:** `false`

## Question

¿Qué datos deben ser visibles en la primera versión y cuáles pueden diferirse sin que la vista pierda valor?

## Options

- Amplitudes filtradas (AGC/Hampel) + varianza y media por subportadora; diferir SSNR/ganancia
- Amplitudes filtradas + varianza + SSNR/ganancia en vivo desde el inicio
- Solo I/Q o amplitudes crudas; el procesamiento se observa en fases posteriores
- Otro (describirlo)

## Final answer

La primera versión debe mostrar únicamente datos crudos/I/Q (o amplitudes crudas) del stream parseado; varianza, medias, SSNR, ganancia y cualquier procesamiento quedan explícitamente diferidos a fases posteriores.

## Rationale

_(none)_

## Change log

- `2026-11-28T05:28:01.354776+00:00` — opened
- `2026-11-28T05:29:44.266412+00:00` — resolved (final_answer="La primera versión debe mostrar únicamente datos crudos/I/Q (o amplitudes crudas) del stream parseado; varianza, medias, SSNR, ganancia y cualquier procesamiento quedan explícitamente diferidos a fases posteriores.")
