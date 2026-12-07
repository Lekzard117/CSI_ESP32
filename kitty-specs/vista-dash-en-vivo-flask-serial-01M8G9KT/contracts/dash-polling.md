# Dash polling contract

## Endpoints y procesos

- Flask (proceso de adquisición): expone `GET /views/latest`.
- Dash (proceso independiente): escucha en `http://127.0.0.1:<CSI_VIEW_PORT>` y
  consulta el endpoint Flask configurado por `CSI_VIEW_API_URL`.
- `GET /views/latest?port=<puerto serie>` responde 200 con `ViewSnapshot` para
  `ok`, `warming_up`, `no_data` y `stale`; responde 404 solo si `port` está vacío.

| Variable | Consumidor | Default | Significado |
|---|---|---|---|
| `CSI_VIEW_API_URL` | Dash | `http://localhost:5000` | URL base del servidor Flask observado. |
| `CSI_VIEW_PORT` | Flask y Dash | `8050` | Puerto HTTP de Dash; Flask configura CORS para este origen. No es el puerto serie. |
| `CSI_SERIAL_PORT` | Dash | `/dev/ttyUSB0` | Puerto serie observado por la vista; queda fijo durante la sesión y no es un control. |
| `CSI_VIEW_POLL_MS` | Dash | `500` | Periodo de polling en milisegundos; rango efectivo 100..5000. |

`SERIAL_PORTS` (adquisición) y `CSI_SERIAL_PORT` (observación) son variables
distintas, aunque en una sesión local apunten al mismo dispositivo.

## Reglas de polling

1. El layout usa un componente de intervalo con periodo de 500 ms como valor inicial, configurable por `CSI_VIEW_POLL_MS` y acotado a 100..5000 ms.
2. Cada tick solicita `/views/latest?port=<port>` y valida el payload contra `view-snapshot.schema.json`.
3. Si `status` es `ok` o `warming_up`, se reemplaza `LastValidCache.snapshot` y se actualiza la vista; en `warming_up` los frames son reales aunque la ventana todavía esté incompleta.
4. Si `status` es `no_data`, `stale` o `port_change`, o si la petición falla (`network_error`), se conserva `LastValidCache` y se muestra el estado con su antigüedad.
5. Nunca se renderizan ceros ni valores sintéticos en lugar de un snapshot ausente.

## Garantía de solo observación

La vista no inicia, detiene ni resetea la adquisición; no envía `SETTIME`, no
cambia el puerto serie y no reconfigura ganancia, AGC ni filtros. El selector de
frame es solo de lectura. El único contrato HTTP nuevo es `GET /views/latest`;
no se añaden endpoints de control.

## CORS

- El Blueprint `/views` habilita CORS solo para `http://localhost:<dash_port>` y `http://127.0.0.1:<dash_port>`, donde `<dash_port>` es `CSI_VIEW_PORT`.
- No se permiten orígenes comodín (`*`) ni credenciales.
- Si la vista se despliega fuera de la máquina local, este contrato debe revisarse antes de habilitar nuevos orígenes.

## Representación visual

- Heatmap: `amplitudes` con ejes `frame` × `subportadora`.
- Vista I/Q: gráfico de `iq.real` e `iq.imag` para el frame más reciente, con selector de frame de solo lectura.
- Indicador de estado: textos `sin datos aún`, `calentando`, `en vivo`, `desactualizado (N s)`.

## Extensibilidad

El callback depende solo de `ViewSnapshot`, no de `CsiWindowViewSource`. Una futura fuente de texto serial crudo debe producir el mismo DTO para que este contrato no cambie.
