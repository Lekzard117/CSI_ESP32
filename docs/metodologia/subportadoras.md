# Selección de subportadoras

## De 64 a 53 subportadoras

El ESP32-CSI-Tool entrega 64 subportadoras en HT20 con una antena RX. Las
primeras 6 y las últimas 5 suelen ser ceros de guarda, por lo que el backend
las descarta:

```text
64 subportadoras crudas
├── 6 de guarda baja
├── 53 útiles
└── 5 de guarda alta
```

Tras el recorte quedan 53 columnas. El índice `26` de esa matriz corresponde
a la subportadora central.

## Subportadora DC

La subportadora central llega siempre a cero: es un **DC offset del
hardware**, no información del canal. Si se deja en la matriz:

- aporta una columna de varianza nula;
- compite artificialmente en rankings de varianza;
- no aporta información de movimiento.

El pipeline la elimina explícitamente con `remove_dc_subcarrier`, y
`subcarrier_selection` también la excluye antes de rankear. Por eso la salida
de `/api/process` tiene 52 columnas para una ventana de 53.

## Matriz de varianza estática

Para seleccionar subportadoras se calcula la varianza temporal de cada una
sobre una captura en reposo o sobre la ventana actual:

$$
V_k = \frac{1}{n-1}\sum_{f=1}^{n}
\left(A_{f,k} - \bar{A}_k\right)^2
$$

Las subportadoras con mayor varianza son las más sensibles al movimiento,
pero también las más sensibles al ruido. Por eso conviene comparar:

| Métrica | Uso |
|---|---|
| Varianza en reposo | Línea base de ruido por subportadora. |
| Varianza con movimiento | Sensibilidad al movimiento. |
| Relación movimiento/reposo | Criterio para conservar una subportadora. |

## Selección actual

`flask_serial.pipeline.subcarrier_selection(data, keep=2)`:

1. elimina la subportadora DC;
2. calcula `np.var(data, axis=0)`;
3. conserva las `keep` columnas de mayor varianza.

```{note}
El pipeline de `/api/process` elimina la DC pero no aplica todavía la
selección top-`keep`; devuelve la varianza de todas las subportadoras útiles.
La selección queda disponible para análisis posteriores y para reducir el
número de series en la etapa estadística.
```
