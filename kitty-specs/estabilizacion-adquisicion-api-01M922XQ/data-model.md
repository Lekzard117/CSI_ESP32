# Data Model: Métricas Temporales de Adquisición

**Mission**: `estabilizacion-adquisicion-api-01M922XQ`

## Entidad: TemporalMetrics

Objeto de valor derivado, no persistido. Se materializa como cuatro claves
dentro de los diccionarios de estadísticas existentes.

| Campo | Tipo | Unidad | Descripción | Invariante |
|-------|------|--------|-------------|------------|
| `rate_hz_effective` | `float` | Hz | Tasa efectiva de frames en la ventana: `(n - 1) / (t_ultimo - t_primero)` | `>= 0.0`; `0.0` si `n < 2` o `span <= 0` |
| `dt_mean_ms` | `float` | ms | Media aritmética de las diferencias consecutivas | `0.0` si `n < 2` |
| `dt_std_ms` | `float` | ms | Desviación estándar poblacional de las diferencias | `>= 0.0`; `0.0` si `n < 2` |
| `gap_count` | `int` | — | Número de intervalos con `dt > 40.0` ms | `0 <= gap_count <= n - 1` |

### Fórmulas

```
n        = len(timestamps)
dts_ms   = [(t[i+1] - t[i]) * 1000.0 for i in range(n - 1)]
span     = timestamps[-1] - timestamps[0]

rate_hz_effective = (n - 1) / span            si n >= 2 y span > 0
                  = 0.0                        en otro caso
dt_mean_ms        = mean(dts_ms)               si n >= 2
                  = 0.0                        si n < 2
dt_std_ms         = pstdev(dts_ms)             si n >= 2
                  = 0.0                        si n < 2
gap_count         = count(dt > 40.0 for dt in dts_ms)
```

**Por qué `n - 1` y no `n`**: `n` frames delimitan exactamente `n - 1`
intervalos. Dividir por `n` contaría un intervalo que no existe y
sobreestimaría la tasa. Esta es la interpretación fijada del brief ("frames
totales" = intervalos medidos), documentada también en `spec.md` FR-001.

Valores de referencia con `ejemplo4.txt` (tolerancia `1e-6`):

| Campo | Valor |
|-------|-------|
| `rate_hz_effective` | `11.10986421277066` |
| `dt_mean_ms` | `90.0101010101016` |
| `dt_std_ms` | `4.298214215731016` |
| `gap_count` | `99` |

### Reglas de validación

- `timestamps` contiene solo frames aceptados por la ventana, en orden de
  llegada.
- No se exige monotonía estricta. Un `dt` negativo se conserva tal cual; el
  módulo no lanza excepción ni reordena.
- `timestamps` vacío o de un elemento es un estado válido, no un error.
- El cálculo no lee el reloj del sistema.

## Entidad: CsiWindow (existente, extendida)

Buffer circular por puerto. Campos relevantes para esta misión:

| Campo existente | Estado | Nota |
|-----------------|--------|------|
| `size`, `buffered`, `ready` | sin cambios | — |
| `total_seen`, `total_accepted`, `total_rejected`, `rejection_rate` | sin cambios | — |
| `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms`, `gap_count` | **nuevos** | Calculados sobre `self._frames` bajo el lock |

**Invariante de coherencia**: los cuatro valores se calculan de la misma lista
de frames que produce `buffered`; no puede haber mezcla con frames de otra
ventana ni de otro puerto.

## Entidad: AcquisitionWorker (existente, extendida)

Hilo de ingesta asociado a un `SerialReader` y a una `CsiWindow`.

| Campo existente | Estado |
|-----------------|--------|
| `port`, `alive`, `frames_ingested`, `frames_dropped`, `last_frame_age_s`, `compensate_agc` | sin cambios |
| `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms`, `gap_count` | **nuevos**, copiados de `self.window.stats` |

**Invariante**: worker y ventana reportan exactamente los mismos cuatro valores
en la misma consulta (no hay cálculo independiente que pueda divergir).

## Contrato de respuesta `/api/status`

Sin cambios de esquema obligatorios; solo campos aditivos.

```json
{
  "servicio": "flask_serial",
  "status": "ok",
  "state": {
    "workers": {
      "/dev/ttyACM0": {
        "port": "/dev/ttyACM0",
        "alive": true,
        "frames_ingested": 10235,
        "frames_dropped": 1,
        "last_frame_age_s": 0.06,
        "compensate_agc": false,
        "rate_hz_effective": 11.10986421277066,
        "dt_mean_ms": 90.0101010101016,
        "dt_std_ms": 4.298214215731016,
        "gap_count": 99
      }
    },
    "windows": {
      "/dev/ttyACM0": {
        "size": 100,
        "buffered": 100,
        "ready": true,
        "total_seen": 10235,
        "total_accepted": 10235,
        "total_rejected": 0,
        "rejection_rate": 0.0,
        "rate_hz_effective": 11.10986421277066,
        "dt_mean_ms": 90.0101010101016,
        "dt_std_ms": 4.298214215731016,
        "gap_count": 99
      }
    }
  }
}
```

Los valores del ejemplo corresponden a `ejemplo4.txt`; en capturas bimodales
la tasa subirá y `gap_count` reflejará los huecos de 40–75 ms.
