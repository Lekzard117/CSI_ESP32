# Referencia de API

Esta sección se genera automáticamente con **sphinx-autoapi** leyendo los
docstrings, las firmas y las anotaciones de tipo del paquete
`flask_serial`. No se edita a mano: cualquier cambio en el código se refleja
al reconstruir la documentación.

```{toctree}
:maxdepth: 3
autoapi/index
```

## Módulos que interesa consultar primero

| Módulo | Responsabilidad |
|---|---|
| `flask_serial.reader` | Abrir el puerto serial, ensamblar líneas y emitir `CsiLine`. |
| `flask_serial.parser` | Convertir una línea CSV cruda del ESP32 en un `CsiLine`. |
| `flask_serial.csi_frame` | Parsear I/Q, recortar guardas y calcular amplitudes. |
| `flask_serial.acquisition` | Hilo que conecta `SerialReader` con `CsiWindow`. |
| `flask_serial.csi_window` | Buffer circular thread-safe y snapshots para el pipeline. |
| `flask_serial.pipeline` | Etapas AGC, Hampel, Savitzky-Golay, DC y varianza. |
| `flask_serial.timing` | Métricas temporales y des-wrap de timestamps. |
| `flask_serial.routes.processing` | Endpoints `/api/latest` y `/api/process`. |
| `flask_serial.routes.health` | Endpoints `/api/status`, `/api/config` y `/api/health`. |

## Nota sobre módulos pendientes

La especificación menciona `flask_serial.stats` para SSNR, prueba t y
Cohen's d, y un endpoint `/api/save`. Ambos están **especificados pero aún no
implementados**; por eso no aparecen en la referencia generada. Su diseño
esperado se describe en {doc}`../metodologia/metricas` y
{doc}`../guias/evaluacion_estadistica`.
