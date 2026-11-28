# Dash polling contract

## Endpoints y procesos

- Flask (proceso de adquisición): expone `GET /views/latest`.
- Dash (proceso independiente): se ejecuta en `http://localhost:8050` por defecto y consulta el endpoint Flask configurado por `CSI_VIEW_API_URL`.

## Reglas de polling

1. El layout usa un componente de intervalo con periodo de 500 ms como valor inicial, configurable por `CSI_VIEW_POLL_MS`.
2. Cada tick solicita `/views/latest?port=<port>` y valida el payload contra `view-snapshot.schema.json`.
3. Si `status == "ok"`, se reemplaza `LastValidCache.snapshot` y se actualiza la vista.
4. Si `status` es `warming_up`, `no_data` o `stale`, o si la petición falla, se conserva `LastValidCache` y se muestra el estado con su antigüedad.
5. Nunca se renderizan ceros ni valores sintéticos en lugar de un snapshot ausente.

## CORS

- El Blueprint `/views` habilita CORS solo para `http://localhost:<dash_port>` y `http://127.0.0.1:<dash_port>`.
- No se permiten orígenes comodín (`*`) ni credenciales.
- Si la vista se despliega fuera de la máquina local, este contrato debe revisarse antes de habilitar nuevos orígenes.

## Representación visual

- Heatmap: `amplitudes` con ejes `frame` × `subportadora`.
- Vista I/Q: gráfico de `iq.real` e `iq.imag` para el frame más reciente, con selector de frame.
- Indicador de estado: textos `sin datos aún`, `calentando`, `en vivo`, `desactualizado (N s)`.

## Extensibilidad

El callback depende solo de `ViewSnapshot`, no de `CsiWindowViewSource`. Una futura fuente de texto serial crudo debe producir el mismo DTO para que este contrato no cambie.
