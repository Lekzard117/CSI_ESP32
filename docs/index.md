# CSI-ESP

Documentación técnica del sistema de **recolección y procesamiento de señales
WiFi CSI** para detección de movimiento. El proyecto combina firmware ESP32,
adquisición serial, un backend Flask y un pipeline de procesamiento de señal.

El objetivo de esta documentación es que el equipo —y cualquier agente que
trabaje sobre el repositorio— pueda responder tres preguntas:

1. **¿Qué existe?** Referencia de API generada desde el código.
2. **¿Por qué está diseñado así?** Metodología, arquitectura y fórmulas.
3. **¿Cómo se reproduce?** Guías paso a paso y plantillas de resultados.

## Capas de la documentación

```{toctree}
:maxdepth: 2
:caption: Capa 1 — Referencia de API
api/index
```

```{toctree}
:maxdepth: 2
:caption: Capa 2 — Metodología y arquitectura
metodologia/montaje
metodologia/pipeline_teorico
metodologia/subportadoras
metodologia/metricas
```

```{toctree}
:maxdepth: 2
:caption: Capa 3 — Reproducibilidad
guias/instalacion
guias/captura_datos
guias/evaluacion_estadistica
```

```{toctree}
:maxdepth: 2
:caption: Capa 4 — Resultados y datasets
resultados/varianza_estatica
resultados/tabla_ssnr
```

## Arquitectura en una vista

```{mermaid}
flowchart LR
    TX[ESP32 emisor] -->|WiFi| RX[ESP32 receptor]
    RX -->|UART / CSI_DATA| FL[Flask]
    FL --> W[CsiWindow]
    W --> P[Pipeline CSI]
    P --> M[Score de movimiento]
    P --> R[Resultados / SSNR]
```

## Estado actual

| Componente | Estado |
|---|---|
| Adquisición serial (`reader`, `parser`, `csi_frame`) | Implementado |
| Ventana deslizante y métricas temporales | Implementado |
| Pipeline AGC + Hampel + Savitzky-Golay + varianza | Implementado |
| API Flask (`/api/status`, `/api/latest`, `/api/process`) | Implementado |
| Módulo `flask_serial.stats` (SSNR, t-test, Cohen's d) | Especificado, pendiente |
| Endpoint `/api/save` | Especificado, pendiente |

## Cómo construir esta documentación

```bash
# Desde la raíz del repositorio
envs/csienv/bin/python -m pip install -r docs/requirements.txt
envs/csienv/bin/python -m sphinx -b html docs docs/_build/html
```

También puedes usar el Makefile:

```bash
make -C docs html
```

El resultado queda en `docs/_build/html/index.html`.
