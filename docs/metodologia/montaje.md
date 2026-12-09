# Montaje experimental

## Objetivo

Capturar la variación de la **Channel State Information (CSI)** de un enlace
WiFi y relacionarla con la presencia o ausencia de movimiento en el entorno.
El montaje debe ser reproducible: mismos roles, mismos puertos, misma
configuración de firmware y mismos parámetros de captura.

## Topología

```{mermaid}
flowchart LR
    subgraph Campo[Espacio físico]
        TX[ESP32 emisor<br/>active_sta]
        RX[ESP32 receptor<br/>active_ap]
        BODY[Persona / objeto en movimiento]
        TX <-->|enlace WiFi| RX
        BODY -.->|perturba el canal| TX
    end

    RX -->|UART: CSI_DATA| HOST[PC host]
    HOST --> READER[SerialReader]
    READER --> WIN[CsiWindow]
    WIN --> PIPE[Pipeline CSI]
```

En la configuración inicial el receptor funciona como punto de acceso y un
dispositivo WiFi (smartphone u otro ESP32) genera tráfico. El receptor captura
CSI del enlace y lo publica por serial.

## Roles del firmware

| Rol | Subproyecto | Función |
|---|---|---|
| Transmisor | `ESP32-CSI-Tool/active_sta` | Se conecta a un AP y genera tráfico UDP. |
| Receptor | `ESP32-CSI-Tool/active_ap` | Recibe CSI de las estaciones conectadas. |
| Pasivo | `ESP32-CSI-Tool/passive` | Escucha en modo promiscuo; no se usa en la configuración inicial. |

## Puertos y hardware

Los nombres de puerto dependen del adaptador USB-UART y del sistema operativo.
Verifica siempre con:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
```

La configuración por defecto del backend usa `/dev/ttyACM0`, pero puede
sobrescribirse con la variable de entorno `SERIAL_PORTS`.

| Elemento | Valor de referencia |
|---|---|
| Baud rate recomendado | 921600 |
| Baud rate histórico | 115200 (limita la tasa real de CSI) |
| Formato de salida | CSV con prefijo `CSI_DATA` |
| Ventana del pipeline | 100 frames |
| Subportadoras tras guardas | 53 |

## Variables experimentales

Para que dos capturas sean comparables, registra al menos:

- distancia y orientación entre emisor y receptor;
- altura de las antenas;
- canal WiFi y ancho de banda;
- presencia de personas y tipo de movimiento;
- duración de la captura;
- configuración de firmware (`sdkconfig` usado);
- condiciones de ruido de fondo.

## Buenas prácticas

1. Fija el canal WiFi para evitar saltos durante la captura.
2. Mantén el emisor y el receptor quietos; el movimiento debe estar en el
   entorno, no en el montaje.
3. Captura una línea base en reposo antes de cada ensayo.
4. Anota la hora y el nombre del archivo de captura.
5. Repite cada condición varias veces para poder aplicar pruebas estadísticas.
