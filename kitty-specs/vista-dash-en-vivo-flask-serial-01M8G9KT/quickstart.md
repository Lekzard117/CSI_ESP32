# Quickstart: Vista en vivo de vectores I/Q CSI

## 1. Entorno

```bash
cd /home/lekzard117/Documentos/CSI-ESP
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m pip install 'dash>=2.14' 'plotly>=5.18' 'flask-cors>=4.0'
```

Versiones verificadas durante WP01–WP04: `dash 4.5.2`, `plotly 7.2.0`,
`flask-cors 5.0.1` y `Flask 3.1.1`. Registrar las versiones exactas del entorno
usado en el activity log de la misión antes de cerrar la implementación. No
instalar dependencias fuera del venv.

## 2. Servidor Flask (proceso 1)

```bash
cd /home/lekzard117/Documentos/CSI-ESP
export SERIAL_PORTS=/dev/ttyUSB0
export SERIAL_BAUD=921600
export CSI_VIEW_PORT=8050  # puerto donde escuchará Dash; Flask configura CORS para este origen
python -m wsgi
```

`SERIAL_PORTS` es el puerto que Flask abre para adquirir. El puerto que la
vista observa se configura aparte con `CSI_SERIAL_PORT` (sección 3); ambos
pueden coincidir, pero son variables distintas.

Verificar contrato:

```bash
curl 'http://localhost:5000/views/latest?port=/dev/ttyUSB0'
```

Sin hardware conectado, la respuesta debe ser `status: no_data` con `warnings`
explicativo, no un error 500. Un `port` vacío responde 404; un puerto sin
ventana de datos responde 200 con `status: no_data`.

## 3. Proceso Dash (proceso 2)

```bash
cd /home/lekzard117/Documentos/CSI-ESP
export CSI_VIEW_API_URL=http://localhost:5000
export CSI_VIEW_PORT=8050
export CSI_SERIAL_PORT=/dev/ttyUSB0
export CSI_VIEW_POLL_MS=500
python -m flask_serial.views.runner
```

Abrir `http://localhost:8050`. Deben verse el heatmap de amplitudes, el gráfico
I/Q y el indicador de frescura.

- `CSI_VIEW_PORT` es el puerto HTTP de Dash; no es el puerto serie.
- `CSI_SERIAL_PORT` es el puerto serie observado y queda fijo durante la
  sesión; no es un control de la vista.
- `CSI_VIEW_POLL_MS` admite el rango 100..5000; fuera de ese rango se recorta.
- Dash escucha solo en `127.0.0.1`. Detener este proceso no detiene la
  adquisición ni el servidor Flask.

## 4. Verificación sin ESP32

Los tests usan un stub de `serial`, igual que `tests/test_parser.py`:

```bash
pytest tests/views -q
```

Verificaciones mínimas esperadas:

- `ViewSnapshot` separa `real`/`imag` y deriva amplitudes del mismo vector.
- `/views/latest` no modifica `/api/latest`.
- `no_data`, `stale`, `port_change` y `network_error` conservan el último
  snapshot válido en el cliente; `warming_up` lo reemplaza por frames reales
  todavía incompletos.
- El layout Dash no aplica AGC/Hampel/SSNR.
- El puerto serie observado (`CSI_SERIAL_PORT`) y el puerto HTTP de Dash
  (`CSI_VIEW_PORT`) se mantienen separados en configuración y DTO.

## 5. Solo observación

La vista no expone comandos para iniciar, detener o resetear la adquisición,
enviar `SETTIME`, cambiar el puerto serie ni reconfigurar ganancia o filtros.
El selector de frame es solo de lectura y no altera la captura. El único
contrato HTTP nuevo es `GET /views/latest`.

## 6. Notas operativas

- El proceso Dash es independiente: detenerlo no detiene la adquisición.
- CORS está restringido a `localhost`/`127.0.0.1` en `CSI_VIEW_PORT`; nunca se
  habilita `*` ni credenciales. No exponer el puerto fuera de la máquina sin
  revisar `contracts/dash-polling.md`.
- La futura fuente de texto serial crudo debe implementar `ViewSource` y
  devolver el mismo `ViewSnapshot`; no requiere cambios en el layout. Esa
  fuente no está implementada en esta misión.

## 7. Verificación empírica de no interferencia (NFR-005)

Sin ESP32 conectado, usando el stub de `serial` de `tests/views`:

1. Detener el proceso Dash y dejar correr Flask 30 s con el flujo activo; anotar el número de frames entregados por el stub y el `age_seconds` de `/views/latest`.
2. Repetir 30 s con `CSI_VIEW_POLL_MS=100` y el proceso Dash activo.
3. Los conteos de frames deben coincidir y la diferencia de antigüedad debe ser < 1 s. Registrar ambos valores, junto con las duraciones de `app.view_update` medidas en WP04/T020, en el activity log.

Si la vista retrasa la captura más de 1 s, NFR-005 no se cumple: detener la vista y reportar el hallazgo.

## 8. Checklist de sesión de calibración (SC-003)

Para cada sesión de calibración, registrar en el activity log: fecha/hora, puerto serie observado (`CSI_SERIAL_PORT`) y si el administrador confirmó visualmente los cuatro puntos siguientes sin abrir otra herramienta:

- [ ] Estado `en vivo` y heatmap de `Amplitud cruda |I+jQ|` visibles, sin ceros ni matrices sintéticas.
- [ ] Gráfico I/Q del frame más reciente con `real`/`imag` identificables.
- [ ] Indicador de antigüedad ≤ 2 s.
- [ ] Estabilidad del vector juzgada solo con la vista.

SC-003 se cumple cuando la confirmación visual ocurre en al menos 9 de 10 sesiones. Es una validación manual, no un gate automático.
