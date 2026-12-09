# Tabla de resultados SSNR

## Propósito

Concentrar en un solo lugar los resultados de separación entre reposo y
movimiento, de modo que sean comparables entre capturas y entre
configuraciones del pipeline.

## Plantilla

| Captura | Condición | AGC | Energía | SSNR (dB) | t | p | Cohen's d |
|---|---|---|---:|---:|---:|---:|---:|
| iq1 | reposo vs movimiento | off | off | — | — | — | — |
| iq1 | reposo vs movimiento | on | off | — | — | — | — |
| iq1 | reposo vs movimiento | off | on | — | — | — | — |

## Cómo llenarla

1. Genera los scores de cada condición con el pipeline (ver
   {doc}`../metodologia/pipeline_teorico`).
2. Calcula SSNR, prueba t y Cohen's d con
   {doc}`../guias/evaluacion_estadistica`.
3. Anota la configuración exacta: `PIPELINE_COMPENSATE_AGC` y
   `PIPELINE_ENERGY_NORMALIZATION`.
4. Conserva los archivos de captura y el script usado.

## Advertencia sobre escalas

La etapa AGC del código compensa **diferencias** respecto a una línea base
(mediana de la ventana o valor calibrado), no ganancias absolutas. Aun así,
con el firmware actual la amplitud ya llega compensada y activar la etapa
empeora la estabilidad. Los scores absolutos tampoco son comparables entre
configuraciones; **sí** lo son las métricas relativas (SSNR, t, d) y las
tendencias.

## Criterios de lectura

| SSNR | Lectura |
|---|---|
| $\leq 0$ dB | Sin separación. |
| 0–3 dB | Separación débil. |
| 3–6 dB | Separación moderada. |
| $> 6$ dB | Separación clara. |

Estos umbrales son orientativos; valídalos con tus propios datos y reporta la
incertidumbre.
