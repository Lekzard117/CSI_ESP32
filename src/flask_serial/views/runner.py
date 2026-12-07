"""Proceso independiente de la vista Dash.

Solo observa la API Flask que ya está en ejecución. No abre puertos ni
controla la toma de datos: detener este proceso no detiene la captura.
"""
from __future__ import annotations

import os
import sys

from flask_serial.views.dash_app import create_dash_app

DEFAULT_API_URL = "http://localhost:5000"
DEFAULT_VIEW_PORT = 8050
DEFAULT_POLL_MS = 500


def _resolve_view_port() -> int:
    raw = os.getenv("CSI_VIEW_PORT", str(DEFAULT_VIEW_PORT))
    try:
        port = int(raw)
    except (TypeError, ValueError):
        print(f"CSI_VIEW_PORT inválido: {raw!r}", file=sys.stderr)
        raise SystemExit(2)
    if not 1 <= port <= 65535:
        print(f"CSI_VIEW_PORT fuera de rango: {port}", file=sys.stderr)
        raise SystemExit(2)
    return port


def main() -> int:
    """Arranca la vista en ``127.0.0.1:<CSI_VIEW_PORT>``."""
    api_url = os.getenv("CSI_VIEW_API_URL", DEFAULT_API_URL)
    poll_ms = int(os.getenv("CSI_VIEW_POLL_MS", str(DEFAULT_POLL_MS)))
    view_port = _resolve_view_port()

    app = create_dash_app(api_url=api_url, poll_ms=poll_ms)
    app.run(host="127.0.0.1", port=view_port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
