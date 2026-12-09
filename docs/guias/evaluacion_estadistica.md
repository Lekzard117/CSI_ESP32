# Evaluación estadística

Esta guía muestra cómo comparar una condición de **reposo** con una de
**movimiento**. El módulo `flask_serial.stats` todavía no está implementado, así
que aquí se usa `scipy` como cálculo provisional.

## Preparar dos conjuntos de scores

El pipeline produce un score de movimiento por instante. Para la comparación
necesitas dos series:

- `rest`: scores de una captura sin movimiento;
- `motion`: scores de una captura con movimiento.

## SSNR

```python
import numpy as np

def ssnr_db(rest, motion):
    p_rest = np.var(rest, ddof=1)
    p_motion = np.var(motion, ddof=1)
    return 10.0 * np.log10(p_motion / p_rest)
```

Un valor mayor que 0 dB indica que la potencia asociada al movimiento supera la
línea base. Los umbrales orientativos están en {doc}`../metodologia/metricas`.

## Prueba t y Cohen's d

```python
from scipy import stats

def compare(rest, motion):
    t_stat, p_value = stats.ttest_ind(rest, motion, equal_var=False)

    n1, n2 = len(rest), len(motion)
    s1, s2 = np.var(rest, ddof=1), np.var(motion, ddof=1)
    sp = np.sqrt(((n1 - 1) * s1 + (n2 - 1) * s2) / (n1 + n2 - 2))
    d = (np.mean(motion) - np.mean(rest)) / sp

    return {
        "t_statistic": float(t_stat),
        "p_value": float(p_value),
        "cohens_d": float(d),
        "n_rest": n1,
        "n_motion": n2,
    }
```

## Supuestos y precauciones

1. **Independencia**: cada score no debe depender de los demás. Si usas ventanas
   solapadas, la independencia se rompe; documenta el solapamiento.
2. **Normalidad**: con muestras grandes la prueba t es robusta, pero revisa
   histogramas y valores atípicos.
3. **Varianza desigual**: usa `equal_var=False` (Welch) salvo que puedas
   justificar varianzas iguales.
4. **Múltiples comparaciones**: si repites el análisis por subportadora, corrige
   por comparaciones múltiples (por ejemplo Holm).
5. **Registra la configuración** del pipeline (AGC, energía, filtros) junto a los
   resultados; cambia el score y por tanto las conclusiones.

## Repetir por subportadora

```python
def ssnr_per_subcarrier(rest_matrix, motion_matrix):
    # matrices (n_frames, n_subcarriers)
    p_rest = np.var(rest_matrix, axis=0, ddof=1)
    p_motion = np.var(motion_matrix, axis=0, ddof=1)
    return 10.0 * np.log10(p_motion / p_rest)
```

Ordena el resultado y revisa si las subportadoras más sensibles coinciden entre
capturas. La selección de subportadoras se explica en
{doc}`../metodologia/subportadoras`.
