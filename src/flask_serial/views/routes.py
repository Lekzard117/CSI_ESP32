"""Contrato HTTP de lectura en vivo: ``GET /views/latest``.

Este endpoint es de solo lectura: no inicia, detiene ni reconfigura la
adquisición. Devuelve siempre el DTO de ``ViewSnapshot``; los estados
``no_data``, ``warming_up`` y ``stale`` son payloads normales (200), no errores.
"""
from __future__ import annotations

import logging
from typing import Any

from flask import Blueprint, current_app, jsonify, request

from flask_serial.views.models import ViewSnapshot
from flask_serial.views.source import CsiWindowViewSource, ViewSource

bp = Blueprint("views", __name__, url_prefix="/views")

DEFAULT_SERIAL_PORT = "/dev/ttyUSB0"
SOURCE_EXTENSION_KEY = "csi_view_source"

logger = logging.getLogger(__name__)


def _get_source() -> ViewSource:
    """Devuelve la fuente inyectada o una instancia única en la app."""
    injected: Any = current_app.config.get("CSI_VIEW_SOURCE")
    if injected is not None:
        return injected

    extensions = current_app.extensions
    cached: Any = extensions.get(SOURCE_EXTENSION_KEY)
    if cached is None:
        cached = CsiWindowViewSource()
        extensions[SOURCE_EXTENSION_KEY] = cached
    return cached


@bp.get("/latest")
def latest():
    """Último snapshot de vista con I/Q complejo y amplitud cruda."""
    port = (request.args.get("port", DEFAULT_SERIAL_PORT) or "").strip()
    if not port:
        return jsonify({"error": "empty port"}), 404

    snapshot: ViewSnapshot = _get_source().get_snapshot(port)
    return jsonify(snapshot.to_dict()), 200
