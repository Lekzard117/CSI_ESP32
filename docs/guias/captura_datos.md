# Captura de datos CSI

## Activar ESP-IDF

```bash
source ~/.espressif/tools/activate_idf_v6.0.1.sh
```

## Compilar y flashear

```bash
cd ESP32-CSI-Tool/active_ap
idf.py fullclean
idf.py -p /dev/ttyACM0 flash monitor
```

Sal del monitor con `Ctrl+]`.

## Baud rate

Cada línea `CSI_DATA` ronda los 500 bytes. A 115200 baud el límite práctico es
de ~9 CSI/s; a 921600 baud se alcanzan ~70–80 CSI/s. Para que el ajuste
sobreviva a `fullclean`, fíjalo en `sdkconfig.defaults`:

```text
CONFIG_ESPTOOLPY_MONITOR_BAUD=921600
CONFIG_MONITOR_BAUD=921600
CONFIG_ESP_CONSOLE_UART_BAUDRATE=921600
CONFIG_CONSOLE_UART_BAUDRATE=921600
```

## Capturar a archivo

```bash
# Captura cruda
idf.py monitor | grep "CSI_DATA" > experimento.csv

# Con timestamp de la PC añadido
idf.py monitor | python ../python_utils/serial_append_time.py > experimento.csv
```

## Visualizar en vivo

```bash
idf.py monitor | python ../python_utils/serial_plot_csi_live.py
```

## Formato de una línea

Cada línea empieza con `CSI_DATA` y sigue el orden:

```text
type,role,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,
aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,
secondary_channel,local_timestamp,ant,sig_len,rx_state,real_time_set,
real_timestamp,len[,agc_gain,fft_gain],CSI_DATA
```

El número de campos antes del vector I/Q depende del firmware del dispositivo:

| Dispositivo | Rol | Campos | Extra |
|---|---|---|---|
| ESP32 estándar | `active_sta` (TX) | 25 | — |
| ESP32-S3 | `active_ap` (RX) | 27 | `agc_gain,fft_gain` tras `len` |

El parser localiza el vector por los corchetes y rellena los campos que
faltan, por lo que acepta las dos variantes: en las líneas de 25 campos,
`agc_gain` y `fft_gain` quedan en `None`. El campo final contiene los pares
I/Q entre corchetes.

## Sincronización de tiempo

- El AP difunde su timestamp a las estaciones conectadas.
- Manualmente, escribe `SETTIME:<unix_seconds>` en el monitor.
- `serial_append_time.py` añade además el tiempo local de la PC.

## Anomalías conocidas

| Síntoma | Causa probable | Acción |
|---|---|---|
| Tasa real muy baja | Baud rate en 115200 | Subir a 921600 vía `sdkconfig.defaults`. |
| Timestamp retrocede a ~0 | Reinicio del reloj del sensor | El backend lo desenvuelve al calcular métricas. |
| Columna 26 siempre cero | DC offset del hardware | El pipeline la elimina. |
| Sin datos | Puerto o rol incorrecto | Revisa `ls /dev/ttyACM*` y el firmware flasheado. |

## Datasets de ejemplo

El repositorio incluye capturas en `DataIQ/` (`iq1.txt`, `iq2.txt.txt`) con 100
frames y 53 subportadoras. Son útiles para validar el pipeline sin hardware.
