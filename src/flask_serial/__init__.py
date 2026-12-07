from __future__ import annotations 
#Permite usar sintaxis moderna de tipos (como dict | None) 
# incluso en versiones de Python donde aún no sería válido evaluarlas en tiempo de ejecución. 
# Las anotaciones se tratan como strings.

from flask import Flask
#patron aplication factory de flask
import atexit
import logging
import os

from flask_serial.models import CsiLine, Role
from flask_serial.parser import parse_line
from flask_serial.reader import SerialReader, create_readers
from flask_serial.routes.commands import send_settime, send_reset

from flask_serial import state as state_module

logger = logging.getLogger(__name__)


def _resolve_dash_port() -> int:
    """Puerto local del proceso Dash; cae a 8050 si ``CSI_VIEW_PORT`` es inválido."""
    raw = os.getenv("CSI_VIEW_PORT", "8050")
    try:
        port = int(raw)
    except (TypeError, ValueError):
        port = 0
    if not 1 <= port <= 65535:
        logger.warning("CSI_VIEW_PORT inválido (%r); usando 8050", raw)
        return 8050
    return port


def create_app(config: dict | None = None) -> Flask:
    """Application factory."""
    """Recibe opcionalmente un diccionario de configuración y devuelve una instancia de Flask ya configurada."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-key-change-me",
        SERIAL_PORTS="/dev/ttyACM0",
        SERIAL_BAUD=int(os.getenv("SERIAL_BAUD", "921600")),  # ⚠️ 115200, no 921600
        PIPELINE_WINDOW_SIZE=int(os.getenv("PIPELINE_WINDOW_SIZE", "100")),
        #PIPELINE_KEEP_SUBCARRIERS=int(os.getenv("PIPELINE_KEEP_SUBCARRIERS", "2")),
        PIPELINE_N_SUBCARRIERS=int(os.getenv("PIPELINE_N_SUBCARRIERS", "53")),
        PIPELINE_TRIM_GUARD=os.getenv("PIPELINE_TRIM_GUARD", "1") == "1",
        # AGC por ganancia de hardware: opt-in explícito (por defecto, off).
        PIPELINE_COMPENSATE_AGC=os.getenv("PIPELINE_COMPENSATE_AGC", "0") == "1",
        # Normalización por energía: off por defecto porque borra movimiento.
        PIPELINE_ENERGY_NORMALIZATION=(
            os.getenv("PIPELINE_ENERGY_NORMALIZATION", "0") == "1"
        ),
    )
    if config:
        app.config.update(config)

    # Registrar blueprints / rutas
    from flask_serial.routes import health, commands, processing, stream, main
    from flask_serial.views.routes import bp as views_bp

    app.register_blueprint(main.bp)  
    app.register_blueprint(health.bp)
    app.register_blueprint(commands.bp)
    app.register_blueprint(processing.bp)
    app.register_blueprint(stream.bp)
    app.register_blueprint(views_bp)

    # CORS solo para el origen local del proceso Dash; nunca para /api/*.
    from flask_cors import CORS

    dash_port = _resolve_dash_port()
    origins = [
        f"http://localhost:{dash_port}",
        f"http://127.0.0.1:{dash_port}",
    ]
    CORS(
        app,
        resources={r"/views/*": {"origins": origins}},
        supports_credentials=False,
    )

    if not app.config.get("TESTING"):
        state_module.app_state = state_module.AppState(
            window_size=app.config["PIPELINE_WINDOW_SIZE"],
            n_subcarriers=app.config["PIPELINE_N_SUBCARRIERS"],
        )
        state_module.app_state.start()
        atexit.register(state_module.app_state.stop)

    return app

__all__ = [
    "CsiLine", "Role", "parse_line",
    "SerialReader", "create_readers",
    "send_settime", "send_reset",
]
