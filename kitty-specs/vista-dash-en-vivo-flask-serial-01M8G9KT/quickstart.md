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

Fijar versiones exactas en el entorno antes de cerrar la implementación. No instalar dependencias fuera del venv.

## 2. Servidor Flask (proceso 1)

```bash
export SERIAL_PORTS=/dev/ttyUSB0
export SERIAL_BAUD=921600
python -m wsgi
```

Verificar contrato:

```bash
curl 'http://localhost:5000/views/latest?port=/dev/ttyUSB0'
```

Sin hardware conectado, la respuesta debe ser `status: no_data` con `warnings` explicativo, no un error 500.

## 3. Proceso Dash (proceso 2)

```bash
export CSI_VIEW_API_URL=http://localhost:5000
export CSI_VIEW_PORT=8050
python -m flask_serial.views.runner
```

Abrir `http://localhost:8050`. Deben verse el heatmap de amplitudes, el gráfico I/Q y el indicador de frescura.

## 4. Verificación sin ESP32

Los tests usan un stub de `serial`, igual que `tests/test_parser.py`:

```bash
pytest tests/views -q
```

Verificaciones mínimas esperadas:

- `ViewSnapshot` separa `real`/`imag` y deriva amplitudes del mismo vector.
- `/views/latest` no modifica `/api/latest`.
- `warming_up`, `no_data` y `stale` conservan el último snapshot válido en el cliente.
- El layout Dash no aplica AGC/Hampel/SSNR.

## 5. Notas operativas

- El proceso Dash es independiente: detenerlo no detiene la adquisición.
- CORS está restringido a `localhost`/`127.0.0.1`; no exponer el puerto fuera de la máquina sin revisar `contracts/dash-polling.md`.
- La futura fuente de texto serial crudo debe implementar `ViewSource` y devolver el mismo `ViewSnapshot`; no requiere cambios en el layout.

## 6. Verificación empírica de no interferencia (NFR-005)

Sin ESP32 conectado, usando el stub de `serial` de `tests/views`:

1. Detener el proceso Dash y dejar correr Flask 30 s con el flujo activo; anotar el número de frames entregados por el stub y el `age_seconds` de `/views/latest`.
2. Repetir 30 s con `CSI_VIEW_POLL_MS=100` y el proceso Dash activo.
3. Los conteos de frames deben coincidir y la diferencia de antigüedad debe ser < 1 s. Registrar ambos valores, junto con las duraciones de `app.view_update` medidas en WP04/T020, en el activity log.

Si la vista retrasa la captura más de 1 s, NFR-005 no se cumple: detener la vista y reportar el hallazgo.

## 7. Checklist de sesión de calibración (SC-003)

Para cada sesión de calibración, registrar en el activity log: fecha/hora, puerto serie observado (`CSI_SERIAL_PORT`) y si el administrador confirmó visualmente los cuatro puntos siguientes sin abrir otra herramienta:

- [ ] Estado `en vivo` y heatmap de `Amplitud cruda |I+jQ|` visibles, sin ceros ni matrices sintéticas.
- [ ] Gráfico I/Q del frame más reciente con `real`/`imag` identificables.
- [ ] Indicador de antigüedad ≤ 2 s.
- [ ] Estabilidad del vector juzgada solo con la vista.

SC-003 se cumple cuando la confirmación visual ocurre en al menos 9 de 10 sesiones. Es una validación manual, no un gate automático.
