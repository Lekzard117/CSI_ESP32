# Contrato: Métricas temporales en `/api/status`

**Mission**: `estabilizacion-adquisicion-api-01M922XQ`
**Tipo**: Extensión aditiva del contrato HTTP existente
**Endpoint**: `GET /api/status`

## Cambio

Se añaden cuatro campos a cada entrada de `state.windows.<puerto>` y de
`state.workers.<puerto>`. Ningún campo existente se elimina, renombra ni cambia
de tipo. No se añaden endpoints nuevos.

## Campos añadidos

| Campo | Tipo JSON | Unidad | Rango | Descripción |
|-------|-----------|--------|-------|-------------|
| `rate_hz_effective` | number | Hz | `>= 0` | Frames efectivos por segundo en la ventana actual |
| `dt_mean_ms` | number | ms | `>= 0` | Media de los intervalos entre frames |
| `dt_std_ms` | number | ms | `>= 0` | Desviación estándar poblacional de los intervalos |
| `gap_count` | integer | — | `>= 0` | Intervalos con `dt > 40.0` ms |

## Semántica

- **Ámbito**: frames actualmente retenidos por la ventana de ese puerto. Un
  frame expulsado por rotación deja de contribuir de inmediato.
- **Fuente temporal**: timestamps de los frames (posible uptime del ESP32).
  Solo se usan diferencias; nunca el reloj del host.
- **Degenerados**: con `buffered < 2` o `span <= 0`, los cuatro valores son
  `0`/`0.0`. La respuesta sigue siendo `200`.
- **Worker y ventana**: los cuatro valores del worker son una copia de los de
  su ventana en el momento de la consulta.

## Ejemplo

```http
GET /api/status HTTP/1.1
Host: 127.0.0.1:5000
```

```json
{
  "status": "ok",
  "state": {
    "windows": {
      "/dev/ttyACM0": {
        "size": 100,
        "buffered": 100,
        "ready": true,
        "rejection_rate": 0.0,
        "rate_hz_effective": 11.10986421277066,
        "dt_mean_ms": 90.0101010101016,
        "dt_std_ms": 4.298214215731016,
        "gap_count": 99
      }
    },
    "workers": {
      "/dev/ttyACM0": {
        "port": "/dev/ttyACM0",
        "alive": true,
        "frames_ingested": 100,
        "frames_dropped": 0,
        "rate_hz_effective": 11.10986421277066,
        "dt_mean_ms": 90.0101010101016,
        "dt_std_ms": 4.298214215731016,
        "gap_count": 99
      }
    }
  }
}
```

## Garantías de compatibilidad

- Los consumidores que ignoran campos desconocidos no se ven afectados.
- `shape`, `status`, `state.readers` y el resto de claves se mantienen.
- El endpoint no abre hardware adicional ni bloquea la ingesta: lee `stats`
  bajo el lock de cada ventana.
