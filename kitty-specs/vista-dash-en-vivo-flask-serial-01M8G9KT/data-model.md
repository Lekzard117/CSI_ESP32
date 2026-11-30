# Data Model: Vista en vivo de vectores I/Q CSI

## ViewSource (protocolo)

Interfaz de lectura de snapshots para la vista. Implementación actual: `CsiWindowViewSource`. Implementación futura documentada, no implementada: `RawSerialViewSource`.

| Method | Returns | Notes |
|---|---|---|
| `get_snapshot(port: str) -> ViewSnapshot` | `ViewSnapshot` | Nunca lanza excepción por falta de datos; devuelve `status=no_data`. |

## CsiWindowViewSource

Lee `flask_serial.state.app_state.get_window(port)` y llama a `window.snapshot()`. Si no hay window o no hay frames, produce un `ViewSnapshot` vacío con `status=no_data`. No modifica la ventana ni el pipeline.

## ViewSnapshot (DTO inmutable)

| Field | Type | Source | Validation / invariant |
|---|---|---|---|
| `port` | `str` | parámetro de consulta | Puerto serie observado (`CSI_SERIAL_PORT`), no el puerto HTTP de Dash (`CSI_VIEW_PORT`). No vacío; valor por defecto `/dev/ttyUSB0`. |
| `status` | `FreshnessStatus` | estado del window + antigüedad | Uno de `no_data`, `warming_up`, `ok`, `stale`. |
| `shape` | `[int, int]` | `snapshot.subcarriers.shape` | Coincide con `len(timestamps) × len(subcarriers)`. |
| `timestamps` | `list[float]` | `snapshot.timestamps` | Orden creciente; vacío si `no_data`. |
| `iq.real` | `list[list[float]]` | `np.real(snapshot.subcarriers)` | Mismas dimensiones que `iq.imag`. |
| `iq.imag` | `list[list[float]]` | `np.imag(snapshot.subcarriers)` | Mismas dimensiones que `iq.real`. |
| `amplitudes` | `list[list[float]]` | `np.abs(snapshot.subcarriers)` | Derivada del mismo vector; **sin** AGC/Hampel/SSNR. |
| `generated_at` | ISO-8601 UTC | reloj del servidor al construir el DTO | Siempre presente. |
| `age_seconds` | `float >= 0` | `now - max(timestamps)` | `0` cuando `no_data`. |
| `warnings` | `list[str]` | validaciones locales | `[]` en el caso normal. |

## FreshnessStatus (enum)

| Value | Meaning | Transition |
|---|---|---|
| `no_data` | No existe window o no hay frames válidos | → `warming_up` cuando aparece el primer frame. |
| `warming_up` | Hay frames pero la ventana aún no alcanza `size` | → `ok` cuando `ready`. |
| `ok` | Snapshot válido y `age_seconds <= 2` | → `stale` cuando `age_seconds > 2`. |
| `stale` | Snapshot válido pero con `age_seconds > 2` | → `ok` cuando llega un snapshot nuevo y coherente. |

**Invariant de visualización**: en `no_data` y `stale`, el cliente conserva el último payload válido y muestra su antigüedad; nunca sustituye valores por ceros ni por datos sintéticos (FR-003, FR-004, NFR-003).

## LastValidCache (cliente Dash)

| Field | Type | Notes |
|---|---|---|
| `snapshot` | `ViewSnapshot \| None` | Último payload retenido con `status=ok` o `warming_up`. |
| `received_at` | ISO-8601 UTC | Para calcular antigüedad en el cliente si falla el polling. |
| `reason` | `str` | Valores previstos: `no_data`, `warming_up`, `stale`, `network_error`, `port_change`. En la implementación actual `warming_up` se representa con `reason=""` y `snapshot.status="warming_up"`. |

`port_change` significa que llegó un payload válido con un `port` distinto al
del snapshot retenido; el cache anterior se conserva y la vista muestra el
estado con su antigüedad. `network_error` cubre una petición fallida o un
payload inválido.

### Semántica de antigüedad retenida

`age_seconds` del DTO describe la antigüedad del vector en el momento de la
respuesta del servidor. El cliente no la congela:

- En `stale`, el cliente retrasa `received_at` por la antigüedad reportada y
  muestra al menos esa antigüedad; el número sigue creciendo con el tiempo.
- En `port_change` y `network_error`, el cliente parte de la última
  antigüedad conocida y le suma el tiempo transcurrido desde `received_at`.
- En `no_data`, si existe un snapshot retenido, se conserva y su antigüedad
  sigue creciendo; si no existe, el indicador muestra `sin datos aún`.

## RawSerialViewSource (futura, no implementada)

Fuente auditable prevista para texto serial crudo. Debe devolver el mismo `ViewSnapshot` para que `dash_app.py` no cambie, poblando igualmente el campo `port` con el puerto serie observado. Se documenta aquí para satisfacer C-003; esta misión no crea el parser ni el endpoint asociado.

## Relaciones

```mermaid
erDiagram
    CSIWINDOW ||--o| CSWINDOWSNAPSHOT : produces
    CSWINDOWSNAPSHOT ||--|| VIEWSNAPSHOT : mapped_by_CsiWindowViewSource
    VIEWSNAPSHOT ||--|| FRESHNESSSTATUS : has
    VIEWSNAPSHOT ||--|| IQMATRIX : contains
    VIEWSNAPSHOT ||--|| AMPLITUDES : derives
    VIEWSNAPSHOT ||--o| LASTVALIDCACHE : cached_by_Dash
    VIEWSOURCE ||--o| CSWINDOWVIEWSOURCE : implements
    VIEWSOURCE ||--o| RAWSERIALVIEWSOURCE : future_implements
```
