# Métricas estadísticas

Esta página describe las métricas que la especificación asigna a
`flask_serial.stats`.

```{warning}
`flask_serial.stats` aún no existe en el código. Las fórmulas de esta página
son la especificación de implementación, no una descripción de funciones ya
disponibles. Mientras tanto, la guía
{doc}`../guias/evaluacion_estadistica` muestra un cálculo provisional con
`scipy`.
```

## SSNR

La relación señal-ruido de la señal CSI compara la potencia asociada al
movimiento con la potencia de la línea base:

$$
\mathrm{SSNR} = 10 \log_{10}\left(
\frac{P_{\text{movimiento}}}{P_{\text{reposo}}}
\right)
$$

donde $P$ puede estimarse como la varianza temporal media de las
subportadoras seleccionadas:

$$
P = \frac{1}{|K|}\sum_{k \in K} V_k
$$

Interpretación:

| SSNR | Lectura |
|---|---|
| $\leq 0$ dB | La señal de movimiento no supera la línea base. |
| 0–3 dB | Separación débil. |
| 3–6 dB | Separación moderada. |
| $> 6$ dB | Separación clara. |

Los umbrales son orientativos y deben validarse con los datos del montaje.

## Prueba t de Student

Para comparar dos condiciones (reposo vs. movimiento) se usa una prueba t para
muestras independientes:

$$
t = \frac{\bar{x}_1 - \bar{x}_2}
{s_p \sqrt{\frac{1}{n_1} + \frac{1}{n_2}}}
$$

con varianza combinada:

$$
s_p = \sqrt{
\frac{(n_1-1)s_1^2 + (n_2-1)s_2^2}
{n_1 + n_2 - 2}
}
$$

Se reporta el valor `p` y se rechaza la hipótesis nula de medias iguales
cuando `p < 0.05`, siempre que se cumplan los supuestos de la prueba.

## Tamaño del efecto: Cohen's d

La significancia estadística no indica magnitud. Cohen's d cuantifica la
diferencia en unidades de desviación estándar:

$$
d = \frac{\bar{x}_1 - \bar{x}_2}{s_p}
$$

Interpretación habitual:

| $|d|$ | Efecto |
|---|---|
| 0.2 | Pequeño |
| 0.5 | Medio |
| 0.8 | Grande |

## Salida esperada del módulo

La implementación futura debería devolver, como mínimo:

```python
{
    "ssnr_db": float,
    "t_statistic": float,
    "p_value": float,
    "cohens_d": float,
    "n_rest": int,
    "n_motion": int,
}
```

Con eso, la capa de resultados puede llenar
{doc}`../resultados/tabla_ssnr` sin recalcular fórmulas a mano.
