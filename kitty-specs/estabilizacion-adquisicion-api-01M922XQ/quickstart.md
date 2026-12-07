# Quickstart: Métricas temporales sin hardware

**Mission**: `estabilizacion-adquisicion-api-01M922XQ`

No hace falta conectar ningún ESP32 para implementar ni validar esta misión.
Las métricas se calculan a partir de timestamps ya presentes en la ventana o en
`ejemplo4.txt`.

## 1. Activar el entorno

```bash
cd /home/lekzard117/Documentos/CSI-ESP
source envs/csienv/bin/activate
# Alternativa sin activar: usar envs/csienv/bin/python en cada comando
```

`python` no está en el PATH del sistema; usa el intérprete del venv.

## 2. Ejecutar las pruebas de las métricas

```bash
envs/csienv/bin/python -m pytest tests/test_timing_metrics.py tests/test_window_stats.py -q
```

Casos cubiertos: ventana vacía, un frame, timestamps idénticos, límite exacto
de 40 ms, patrón bimodal sintético, no monotonía, rotación de ventana, worker
sin frames y captura `ejemplo4.txt`.

## 3. Validar con la captura real

```bash
envs/csienv/bin/python - <<'PY'
import json
from flask_serial.timing import temporal_metrics

ts = json.load(open("ejemplo4.txt"))["timestamps"]
print(temporal_metrics(ts))
PY
```

Salida esperada (tolerancia `1e-6`):

```python
{
    "rate_hz_effective": 11.10986421277066,
    "dt_mean_ms": 90.0101010101016,
    "dt_std_ms": 4.298214215731016,
    "gap_count": 99,
}
```

`ejemplo4.txt` está en la raíz y no se versiona; si no existe, la prueba
correspondiente se omite (`pytest.skip`).

## 4. Ver las métricas en el endpoint (opcional, sin dispositivo)

Con el servidor levantado, aunque no haya ESP32 conectado:

```bash
curl -s http://127.0.0.1:5000/api/status | python -m json.tool
```

Si no hay ventanas, `state.windows` y `state.workers` estarán vacíos y la
respuesta seguirá siendo válida. Con un dispositivo conectado, cada entrada
mostrará los cuatro campos nuevos.

## 5. Suite completa de regresión

```bash
envs/csienv/bin/python -m pytest tests -q
```

Debe pasar sin abrir puertos serie. Las pruebas de `tests/views` no cambian.

## 6. Rendimiento y concurrencia

```bash
envs/csienv/bin/python -m pytest tests/test_performance.py tests/test_concurrency.py -q
```

- `test_performance.py` verifica NFR-001: `temporal_metrics` para 100 frames y la
  construcción del JSON de `/api/latest` por debajo de 5 ms.
- `test_concurrency.py` verifica NFR-002: lecturas de `stats`/`snapshot`
  concurrentes con `append` sin excepciones ni valores incoherentes.

## 7. Escenarios funcionales

```bash
envs/csienv/bin/python - <<'PY'
from flask_serial.timing import temporal_metrics

# Ideal: 11 Hz uniforme (100 frames, 90.909 ms)
uniform = [i * 0.090909 for i in range(100)]
# Campo: ~58 Hz bimodal (55% dt<=6 ms, 25% gaps ~49 ms, 20% intermedios)
bimodal = [0.0]
pattern = [0.005] * 55 + [0.049441] * 25 + [0.010] * 19
for dt in pattern:
    bimodal.append(bimodal[-1] + dt)
for name, ts in (("uniforme", uniform), ("bimodal", bimodal)):
    m = temporal_metrics(ts)
    print(name, m["rate_hz_effective"], m["gap_count"], m["dt_std_ms"])
PY
```

Ambos escenarios deben producir métricas finitas y coherentes: el uniforme con
`dt_std_ms ≈ 0` y `gap_count = 99` (todos sus intervalos superan 40 ms), y el
bimodal con `dt_std_ms` alto y `gap_count = 25`.

## Criterio de aceptación

`GET /api/status` muestra `rate_hz_effective`, `dt_mean_ms`, `dt_std_ms` y
`gap_count` calculados de la ventana actual —no constantes— tanto en
`state.windows.<puerto>` como en `state.workers.<puerto>`.
