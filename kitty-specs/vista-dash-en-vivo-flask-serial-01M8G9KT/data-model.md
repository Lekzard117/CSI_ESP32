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
| `port` | `str` | parámetro de consulta | No vacío; valor por defecto `/dev/ttyUSB0`. |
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
| `ok` | Snapshot válido y `age_seconds <= 2` | → `stale` si expira el plazo o cambia puerto/calibración. |
| `stale` | Snapshot válido pero antiguo o de configuración anterior | → `ok` cuando llega un snapshot nuevo y coherente. |

**Invariant de visualización**: en `no_data` y `stale`, el cliente conserva el último payload válido y muestra su antigüedad; nunca sustituye valores por ceros ni por datos sintéticos (FR-003, FR-004, NFR-003).

## LastValidCache (cliente Dash)

| Field | Type | Notes |
|---|---|---|
| `snapshot` | `ViewSnapshot \| None` | Último payload con `status=ok`. |
| `received_at` | ISO-8601 UTC | Para calcular antigüedad en el cliente si falla el polling. |
| `reason` | `str` | `no_data`, `stale`, `network_error` o `port_change`. |

## RawSerialViewSource (futura, no implementada)

Fuente auditable prevista para texto serial crudo. Debe devolver el mismo `ViewSnapshot` para que `dash_app.py` no cambie. Se documenta aquí para satisfacer C-003; esta misión no crea el parser ni el endpoint asociado.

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
