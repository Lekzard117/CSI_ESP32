# Instalación y entorno

Esta guía describe cómo preparar el entorno para ejecutar el backend y para
construir esta documentación.

## Requisitos

| Componente | Versión de referencia |
|---|---|
| Python | 3.13 |
| ESP-IDF | v6.0.1 (solo para firmware) |
| Sistema | Linux (puertos `/dev/ttyACM*` o `/dev/ttyUSB*`) |

El proyecto usa un entorno virtual dedicado en `envs/csienv/`.

## Backend Flask

```bash
# Desde la raíz del repositorio
envs/csienv/bin/python -m pip install -e .

# Dependencias de adquisición y análisis
envs/csienv/bin/python -m pip install numpy matplotlib scipy pyserial
```

Verifica que el paquete se importa desde el árbol de trabajo:

```bash
envs/csienv/bin/python -c "import flask_serial; print(flask_serial.__file__)"
```

## Documentación

Las dependencias de Sphinx viven en `docs/requirements.txt`:

```bash
envs/csienv/bin/python -m pip install -r docs/requirements.txt
```

## Firmware ESP32

Antes de cualquier comando `idf.py` hay que activar ESP-IDF:

```bash
source ~/.espressif/tools/activate_idf_v6.0.1.sh
```

La configuración (`sdkconfig`) es por subproyecto. Consulta
{doc}`captura_datos` para el flujo de flasheo y captura.

## Variables de entorno del backend

`create_app` lee la configuración de `os.getenv`. Las variables relevantes:

| Variable | Default | Efecto |
|---|---|---|
| `SERIAL_PORTS` | `/dev/ttyACM0` | Puerto(s) serial(es) a abrir. |
| `SERIAL_BAUD` | `921600` | Baud rate de lectura. |
| `PIPELINE_WINDOW_SIZE` | `100` | Frames por ventana. |
| `PIPELINE_N_SUBCARRIERS` | `53` | Subportadoras tras recortar guardas. |
| `PIPELINE_COMPENSATE_AGC` | `0` | Activa la etapa AGC. |
| `PIPELINE_ENERGY_NORMALIZATION` | `0` | Activa la normalización por energía. |

```{note}
`src/.env` no se carga automáticamente desde el código. Si usas la CLI de
Flask, esta puede cargarlo; en otros casos exporta las variables en la shell.
```

## Verificación rápida

```bash
# Construir la documentación
make -C docs html

# Ejecutar la suite de pruebas del backend
envs/csienv/bin/python -m pytest tests -q
```
