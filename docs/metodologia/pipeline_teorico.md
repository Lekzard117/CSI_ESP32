# Diseño del pipeline de procesamiento

El pipeline convierte una ventana de frames CSI en un **score de movimiento**
por instante. Cada etapa es una función pura sobre una matriz de amplitudes
con forma `(n_frames, n_subcarriers)`.

## Cadena de procesamiento

```{mermaid}
flowchart LR
    IQ[I/Q crudo] --> AMP["Amplitud |I+jQ|"]
    AMP --> DC[Eliminar DC]
    DC --> AGC[AGC por ganancia]
    AGC --> HAMPEL[Hampel]
    HAMPEL --> SG[Savitzky-Golay]
    SG --> VAR[Varianza temporal]
    VAR --> SCORE[Score de movimiento]

    AGC -. opcional .-> EN["¿Normalización por energía?"]
    EN -. desactivada por defecto .-> HAMPEL
```

## 1. Extracción de amplitud

El firmware entrega pares I/Q. El backend reconstruye el complejo
$z = I + jQ$ y calcula la amplitud:

$$
A_{f,k} = \left| z_{f,k} \right|
$$

donde $f$ indexa el frame y $k$ la subportadora. La fase no se usa en el
score actual, pero queda disponible en `CsiFrame.subcarriers`.

## 2. Compensación AGC

El receptor ajusta automáticamente su ganancia. Ese ajuste multiplica todas
las subportadoras de un frame por un factor común. La corrección es
**relativa a una ganancia de referencia** $G_{\text{base}}$ (la mediana de la
ventana o una línea base calibrada), no a la ganancia absoluta:

$$
\rho_f = 10^{-(G_f - G_{\text{base}}) / 20}
$$

$$
\tilde{A}_{f,k} = A_{f,k} \cdot \rho_f
$$

Usar la ganancia absoluta ($\rho_f = 10^{-G_f/20}$) atenuaría un frame de
50 dB por un factor de $10^{-2.5}$ y destruiría la señal. Es la misma
corrección relativa que aplica el componente de Espressif
`esp_csi_gain_ctrl`: registra una línea base (la mediana de al menos 50
muestras), calcula un factor multiplicativo a partir de la diferencia
$\Delta G$ y lo aplica directamente sobre las muestras crudas int8.

En el código: `flask_serial.pipeline.agc_compensation`. La etapa solo se
ejecuta si `PIPELINE_COMPENSATE_AGC=1`; por defecto está desactivada.

```{warning}
El firmware `active_ap` del ESP32-S3 **no** compensa en el dispositivo:
imprime las muestras crudas y agrega `agc_gain,fft_gain` como campos
informativos. Aun así, compensar en el backend **empeora** la estabilidad del
score, porque la amplitud medida no depende de la ganancia reportada:

- correlación entre amplitud media y `agc_gain`: 0.04
- pendiente de la regresión: 0.008 dB por unidad
- $R^2$: 0.002

Medido sobre 761 frames (29 s en reposo, sin saturación: amplitud máxima 16
de 127). Si la ganancia escalara la señal, la pendiente esperada sería
positiva y del orden del paso real del AGC. Como no lo es, `agc_gain` se
comporta como la señal de control de un lazo que ya mantiene constante la
salida del ADC, no como un factor que haya que deshacer.

Mantener `PIPELINE_COMPENSATE_AGC=0`. Solo tendría sentido si se fija la
ganancia a mano con `esp_csi_gain_ctrl_set_rx_force_gain` y se comparan
capturas tomadas con ganancias forzadas distintas.
```

```{important}
La normalización por energía (dividir cada frame por su RMS) es una etapa
**distinta** y está desactivada por defecto (`frame_energy_normalization`).
Sirve para comparar formas de subportadoras, pero borra cambios reales de
potencia causados por movimiento.
```

## 3. Filtro Hampel

El filtro Hampel elimina picos aislados sin suavizar la señal completa. Para
cada muestra $x_i$ se calcula la mediana de su vecindario **sin incluirla**:

$$
\tilde{x}_i = \operatorname{median}\left(x_{i-k}, \ldots, x_{i-1},
x_{i+1}, \ldots, x_{i+k}\right)
$$

$$
\mathrm{MAD}_i = \operatorname{median}\left(\left|x_j - \tilde{x}_i\right|\right)
$$

La muestra se reemplaza si:

$$
\left|x_i - \tilde{x}_i\right| > n_\sigma \cdot 1.4826 \cdot \mathrm{MAD}_i
$$

Valores actuales: $k = 3$, $n_\sigma = 3$. El factor $1.4826$ hace que el MAD
sea comparable con una desviación estándar en una distribución normal.

## 4. Suavizado Savitzky-Golay

Savitzky-Golay ajusta un polinomio local y preserva mejor los picos que un
promedio móvil. Parámetros actuales: `window_length=15`, `polyorder=3`.

## 5. Varianza temporal

Para cada subportadora se calcula la varianza en una ventana deslizante de
`frame_size` frames:

$$
V_{f,k} = \frac{1}{m}\sum_{j=f}^{f+m-1}
\left(\tilde{A}_{j,k} - \mu_{f,k}\right)^2
$$

donde $m$ es `frame_size` (5 por defecto). Valores altos indican cambios
rápidos de amplitud, compatibles con movimiento.

## 6. Score de movimiento

El score actual es la varianza temporal por subportadora. Para obtener un
único valor por instante se puede promediar sobre las subportadoras
seleccionadas:

$$
S_f = \frac{1}{|K|}\sum_{k \in K} V_{f,k}
$$

La elección de $K$ (subportadoras) se describe en
{doc}`subportadoras`.

## Parámetros actuales

| Etapa | Parámetro | Valor |
|---|---|---|
| Ventana | `PIPELINE_WINDOW_SIZE` | 100 frames |
| Guardas | `GUARD_LOW` / `GUARD_HIGH` | 6 / 5 |
| AGC | `PIPELINE_COMPENSATE_AGC` | 0 (off) |
| Energía | `PIPELINE_ENERGY_NORMALIZATION` | 0 (off) |
| Hampel | `k` / `nsigma` | 3 / 3 |
| Savitzky-Golay | `window_length` / `polyorder` | 15 / 3 |
| Varianza | `frame_size` | 5 |
