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
