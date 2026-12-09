"""Vista Dash independiente que observa ``GET /views/latest``.

Este proceso solo lee la instantánea ya publicada por la API Flask. No abre
puertos, no inicia la toma de datos y no aplica calibración: el heatmap usa la
amplitud cruda que entrega la API.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable
from urllib.parse import quote
from urllib.request import urlopen

import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dcc, html

from flask_serial.views.validation import normalise_payload, validate_payload

DEFAULT_API_URL = "http://localhost:5000"
DEFAULT_POLL_MS = 500
MIN_POLL_MS = 100
MAX_POLL_MS = 5000
DEFAULT_SERIAL_PORT = "/dev/ttyACM0"
HTTP_TIMEOUT_SECONDS = 1.0

Fetcher = Callable[[str, str], dict[str, Any]]


@dataclass
class LastValidCache:
    """Última instantánea válida retenida por el cliente Dash."""

    snapshot: dict[str, Any] | None
    received_at: str | None
    reason: str = ""


def fetch_snapshot(api_url: str, serial_port: str) -> dict[str, Any]:
    """Lee y valida una instantánea; lanza si el payload no es confiable."""
    url = f"{api_url.rstrip('/')}/views/latest?port={quote(serial_port)}"
    with urlopen(url, timeout=HTTP_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))
    valid, reason = validate_payload(payload)
    if not valid:
        raise ValueError(f"invalid payload: {reason}")
    return normalise_payload(payload)


def _cache_from_store(cache_data: Any) -> LastValidCache:
    if not isinstance(cache_data, dict):
        return LastValidCache(snapshot=None, received_at=None)
    snapshot = cache_data.get("snapshot")
    if not isinstance(snapshot, dict):
        snapshot = None
    return LastValidCache(
        snapshot=snapshot,
        received_at=cache_data.get("received_at"),
        reason=str(cache_data.get("reason") or ""),
    )


def _age_seconds(cache: LastValidCache, now: datetime) -> int:
    """Antigüedad visible del snapshot retenido.

    ``received_at`` marca cuándo se recibió el payload que describe la
    antigüedad mostrada. Para ``stale`` se retrasa esa marca por la
    antigüedad reportada, de modo que el número sea el del vector retenido y
    no el congelado en el momento de su captura. En el resto de estados
    retenidos la antigüedad crece con el tiempo transcurrido.
    """
    if cache.snapshot is None:
        return 0

    base = 0
    value = cache.snapshot.get("age_seconds")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        base = int(max(0.0, float(value)))

    if not cache.received_at:
        return base
    try:
        received = datetime.fromisoformat(cache.received_at)
    except ValueError:
        return base
    if received.tzinfo is None:
        received = received.replace(tzinfo=timezone.utc)

    elapsed = int(max(0.0, (now - received).total_seconds()))
    if cache.reason == "stale":
        return max(base, elapsed)
    return base + elapsed


def _observed_received_at(payload: dict[str, Any], now: datetime) -> str:
    """Retrasa ``received_at`` por la antigüedad que reporta un payload stale."""
    value = payload.get("age_seconds")
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
        return (now - timedelta(seconds=float(value))).isoformat()
    return now.isoformat()


def _status_label(cache: LastValidCache, now: datetime) -> str:
    if cache.snapshot is None:
        return "sin datos aún"
    if cache.reason == "" and cache.snapshot.get("status") == "warming_up":
        return "calentando"
    if cache.reason == "" and cache.snapshot.get("status") == "ok":
        return "en vivo"
    return f"desactualizado ({_age_seconds(cache, now)} s)"


def _selected_frame(frame_value: Any, snapshot: dict[str, Any] | None) -> int | None:
    if snapshot is None:
        return None
    rows = len(snapshot["iq"]["real"])
    if rows == 0:
        return None
    if isinstance(frame_value, int) and not isinstance(frame_value, bool):
        if 0 <= frame_value < rows:
            return frame_value
    return rows - 1


def _frame_options(snapshot: dict[str, Any] | None) -> list[dict[str, Any]]:
    if snapshot is None:
        return []
    return [
        {"label": f"frame {index} (t={float(timestamp):.3f})", "value": index}
        for index, timestamp in enumerate(snapshot.get("timestamps") or [])
    ]


def _heatmap_figure(snapshot: dict[str, Any] | None) -> go.Figure:
    if snapshot is None:
        figure = go.Figure()
        figure.add_annotation(text="sin datos aún", showarrow=False)
        figure.update_layout(title="Amplitud cruda |I+jQ|")
        return figure

    amplitudes = snapshot["amplitudes"]
    rows = len(amplitudes)
    cols = len(amplitudes[0]) if rows else 0
    figure = go.Figure(
        data=go.Heatmap(
            z=amplitudes,
            x=list(range(cols)),
            y=list(range(rows)),
            colorscale="Viridis",
            colorbar={"title": "|I+jQ|"},
        )
    )
    figure.update_layout(
        title="Amplitud cruda |I+jQ|",
        xaxis_title="subportadora",
        yaxis_title="frame",
        margin={"l": 40, "r": 10, "t": 50, "b": 40},
    )
    return figure


def _iq_figure(snapshot: dict[str, Any] | None, frame_index: int | None) -> go.Figure:
    if snapshot is None or not snapshot.get("iq", {}).get("real"):
        figure = go.Figure()
        figure.add_annotation(text="sin datos aún", showarrow=False)
        figure.update_layout(title="Vector I/Q por subportadora")
        return figure

    real = snapshot["iq"]["real"]
    imag = snapshot["iq"]["imag"]
    index = frame_index if frame_index is not None else len(real) - 1
    subcarriers = list(range(len(real[index])))
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(x=subcarriers, y=real[index], mode="lines+markers", name="I")
    )
    figure.add_trace(
        go.Scatter(x=subcarriers, y=imag[index], mode="lines+markers", name="Q")
    )
    figure.update_layout(
        title=f"Vector I/Q — frame {index}",
        xaxis_title="subportadora",
        yaxis_title="valor",
        margin={"l": 40, "r": 10, "t": 50, "b": 40},
    )
    return figure


def create_dash_app(
    api_url: str | None = None,
    poll_ms: int | None = None,
    fetcher: Fetcher | None = None,
) -> Dash:
    """Construye la app Dash; ``fetcher`` permite inyectar la lectura en tests."""
    resolved_api_url = api_url or os.getenv("CSI_VIEW_API_URL", DEFAULT_API_URL)
    if poll_ms is None:
        poll_ms = int(os.getenv("CSI_VIEW_POLL_MS", str(DEFAULT_POLL_MS)))
    resolved_poll_ms = max(MIN_POLL_MS, min(MAX_POLL_MS, int(poll_ms)))
    serial_port = os.getenv("CSI_SERIAL_PORT", DEFAULT_SERIAL_PORT)
    fetch = fetcher or fetch_snapshot

    app = Dash(__name__, title="CSI I/Q en vivo")
    app.server.config["CSI_VIEW_API_URL"] = resolved_api_url
    app.server.config["CSI_VIEW_POLL_MS"] = resolved_poll_ms
    app.server.config["CSI_SERIAL_PORT"] = serial_port

    app.layout = html.Div(
        [
            html.H3("CSI en vivo — vectores I/Q"),
            html.Div(
                id="view-status",
                style={"fontWeight": "bold", "marginBottom": "8px"},
            ),
            html.Div(
                [
                    html.Label("Frame observado (solo observación)", title="Solo observación"),
                    dcc.Dropdown(
                        id="frame-selector",
                        clearable=False,
                        placeholder="Solo observación",
                    ),
                ],
                title="Solo observación",
                style={"marginBottom": "12px"},
            ),
            html.Div([dcc.Graph(id="amplitude-heatmap")]),
            html.Div([dcc.Graph(id="iq-figure")]),
            dcc.Store(id="view-cache", data=None),
            dcc.Interval(id="view-interval", interval=resolved_poll_ms, n_intervals=0),
        ],
        style={"maxWidth": "1100px", "margin": "0 auto", "fontFamily": "sans-serif"},
    )

    def update_view(
        n_intervals: int,
        frame_value: Any,
        cache_data: Any,
    ) -> tuple[Any, go.Figure, go.Figure, list[dict[str, Any]], Any, dict[str, Any]]:
        cache = _cache_from_store(cache_data)
        now = datetime.now(timezone.utc)

        try:
            payload = fetch(resolved_api_url, serial_port)
        except Exception:
            cache = LastValidCache(
                snapshot=cache.snapshot,
                received_at=cache.received_at,
                reason="network_error",
            )
        else:
            status = payload["status"]
            if status in ("ok", "warming_up"):
                previous_port = (cache.snapshot or {}).get("port")
                if cache.snapshot is not None and payload["port"] != previous_port:
                    cache = LastValidCache(
                        snapshot=cache.snapshot,
                        received_at=cache.received_at,
                        reason="port_change",
                    )
                else:
                    cache = LastValidCache(
                        snapshot=payload,
                        received_at=now.isoformat(),
                        reason="",
                    )
            else:
                if status == "stale":
                    received_at = _observed_received_at(payload, now)
                else:
                    received_at = cache.received_at
                cache = LastValidCache(
                    snapshot=cache.snapshot,
                    received_at=received_at,
                    reason=status,
                )

        snapshot = cache.snapshot
        selected = _selected_frame(frame_value, snapshot)
        return (
            _status_label(cache, now),
            _heatmap_figure(snapshot),
            _iq_figure(snapshot, selected),
            _frame_options(snapshot),
            selected,
            {
                "snapshot": cache.snapshot,
                "received_at": cache.received_at,
                "reason": cache.reason,
            },
        )

    app.callback(
        Output("view-status", "children"),
        Output("amplitude-heatmap", "figure"),
        Output("iq-figure", "figure"),
        Output("frame-selector", "options"),
        Output("frame-selector", "value"),
        Output("view-cache", "data"),
        Input("view-interval", "n_intervals"),
        Input("frame-selector", "value"),
        State("view-cache", "data"),
    )(update_view)
    app.view_update = update_view

    return app
