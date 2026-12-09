# Varianza estática por subportadora

## Propósito

Antes de elegir subportadoras conviene saber cuánto varía cada una **sin
movimiento**. Esa línea base de ruido define el piso contra el que se compara la
señal útil.

## Cómo calcularla

1. Captura una ventana en reposo con el montaje fijo.
2. Extrae la matriz de amplitudes `(n_frames, n_subcarriers)`.
3. Elimina la subportadora DC (índice 26 tras las guardas).
4. Calcula la varianza temporal por columna.

```python
import numpy as np

# amplitudes: (n_frames, 53)
data = np.delete(amplitudes, 26, axis=1)   # (n_frames, 52)
varianza_reposo = np.var(data, axis=0, ddof=1)
```

## Tabla de referencia

Sustituye los valores por los de tu captura. La estructura sirve como plantilla.

| Subportadora | Varianza reposo | Varianza movimiento | Relación |
|---:|---:|---:|---:|
| 0 | — | — | — |
| 1 | — | — | — |
| … | — | — | — |
| 51 | — | — | — |

## Interpretación

- Una subportadora con varianza de reposo alta es ruidosa: aporta poco valor
  discriminativo.
- Una subportadora con varianza de movimiento alta y reposo baja es candidata a
  conservarse.
- La relación movimiento/reposo resume ambas cosas en un solo número.

```{note}
La subportadora DC se excluye siempre porque su amplitud es cero por diseño del
hardware. Si aparece como "la menos variable", es un artefacto, no una señal
estable.
```

## Reproducibilidad

Registra junto a la tabla:

- archivo de captura y fecha;
- canal WiFi y ancho de banda;
- distancia entre emisor y receptor;
- configuración del pipeline usada.
