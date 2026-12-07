"""Pruebas del proceso Dash independiente (WP03).

No levantan servidor ni navegador: inyectan un ``fetcher`` falso y llaman
directamente al callback ``app.view_update``.
"""
from __future__ import annotations

import math
from pathlib import Path
from urllib.error import URLError

import pytest

from flask_serial.views.dash_app import create_dash_app
from flask_serial.views.validation import normalise_payload, validate_payload

VIEWS_DIR = Path(__file__).parents[2] / "src" / "flask_serial" / "views"

REQUIRED_IDS = (
    "view-cache",
    "view-interval",
    "view-status",
    "frame-selector",
    "amplitude-heatmap",
    "iq-figure",
)


def _payload(status: str = "ok", age: float = 0.2, port: str = "/dev/ttyUSB0") -> dict:
    """Snapshot de ejemplo válido contra ``view-snapshot.schema.json``."""
    if status == "no_data":
        return {
            "port": port,
            "status": status,
            "shape": [0, 0],
            "timestamps": [],
            "iq": {"real": [], "imag": []},
            "amplitudes": [],
            "generated_at": "2026-11-30T12:00:00Z",
            "age_seconds": 0.0,
            "warnings": ["no_window"],
        }

    real = [[1.0, 3.0, 0.0], [5.0, 6.0, 7.0]]
    imag = [[2.0, -1.0, 4.0], [0.0, 8.0, -7.0]]
    amplitudes = [
        [math.hypot(r, i) for r, i in zip(real_row, imag_row)]
        for real_row, imag_row in zip(real, imag)
    ]
    return {
        "port": port,
        "status": status,
        "shape": [2, 3],
        "timestamps": [100.0, 100.1],
        "iq": {"real": real, "imag": imag},
        "amplitudes": amplitudes,
        "generated_at": "2026-11-30T12:00:00Z",
        "age_seconds": age,
        "warnings": ["stale_snapshot"] if status == "stale" else [],
    }


class FakeFetcher:
    """Fetcher controlable que registra las llamadas."""

    def __init__(self, payload: dict | None = None) -> None:
        self.payload = payload
        self.error: Exception | None = None
        self.calls: list[tuple[str, str]] = []

    def __call__(self, api_url: str, serial_port: str) -> dict:
        self.calls.append((api_url, serial_port))
        if self.error is not None:
            raise self.error
        assert self.payload is not None
        return self.payload


def _app(fetcher: FakeFetcher):
    return create_dash_app(
        api_url="http://localhost:5000", poll_ms=500, fetcher=fetcher
    )


# --------------------------------------------------------------------------- #
# T012/T015 — Layout y render
# --------------------------------------------------------------------------- #
def test_layout_exposes_the_six_observation_ids():
    app = _app(FakeFetcher(_payload()))
    rendered = repr(app.layout)

    for component_id in REQUIRED_IDS:
        assert component_id in rendered


def test_ok_payload_renders_live_view_and_figures():
    payload = _payload()
    app = _app(FakeFetcher(payload))

    status, heatmap, iq, options, value, cache = app.view_update(0, None, None)

    assert "en vivo" in status
    assert cache["snapshot"]["status"] == "ok"
    assert heatmap.data, "el heatmap debe tener datos"
    assert [[float(v) for v in row] for row in heatmap.data[0].z] == payload["amplitudes"]
    assert "Amplitud cruda |I+jQ|" in heatmap.layout.title.text
    assert [trace.name for trace in iq.data] == ["I", "Q"]
    assert [opt["label"] for opt in options] == ["frame 0 (t=100.000)", "frame 1 (t=100.100)"]
    assert value == 1


def test_callback_reports_configured_port_and_api():
    fetcher = FakeFetcher(_payload())
    app = _app(fetcher)

    app.view_update(0, None, None)

    assert fetcher.calls == [("http://localhost:5000", "/dev/ttyUSB0")]


# --------------------------------------------------------------------------- #
# T013/T015 — Retención del último snapshot válido
# --------------------------------------------------------------------------- #
def test_stale_payload_keeps_last_valid_snapshot():
    fetcher = FakeFetcher(_payload())
    app = _app(fetcher)
    *_, first_cache = app.view_update(0, None, None)

    fetcher.payload = _payload(status="stale", age=9.0)
    status, heatmap, *_rest, second_cache = app.view_update(1, 0, first_cache)

    assert "desactualizado" in status
    assert second_cache["snapshot"]["status"] == "ok"
    assert second_cache["snapshot"]["amplitudes"] == first_cache["snapshot"]["amplitudes"]
    assert [[float(v) for v in row] for row in heatmap.data[0].z] == first_cache["snapshot"]["amplitudes"]


def test_network_error_keeps_last_valid_snapshot():
    fetcher = FakeFetcher(_payload())
    app = _app(fetcher)
    *_, first_cache = app.view_update(0, None, None)

    fetcher.error = URLError("connection refused")
    status, _heatmap, _iq, _options, _value, second_cache = app.view_update(
        1, 0, first_cache
    )

    assert "desactualizado" in status
    assert second_cache["snapshot"]["status"] == "ok"
    assert second_cache["snapshot"]["amplitudes"] == first_cache["snapshot"]["amplitudes"]


def test_invalid_payload_does_not_corrupt_the_cache():
    fetcher = FakeFetcher(_payload())
    app = _app(fetcher)
    *_, first_cache = app.view_update(0, None, None)

    fetcher.payload = _payload()
    fetcher.payload["status"] = "bad"
    status, _heatmap, _iq, _options, _value, second_cache = app.view_update(
        1, 0, first_cache
    )

    assert "desactualizado" in status
    assert second_cache["snapshot"]["status"] == "ok"


def test_initial_no_data_shows_empty_state_without_fabricating_matrices():
    app = _app(FakeFetcher(_payload(status="no_data")))

    status, heatmap, iq, options, value, cache = app.view_update(0, None, None)

    assert "sin datos aún" in status
    assert cache["snapshot"] is None
    assert not heatmap.data
    assert not iq.data
    assert options == []
    assert value is None


# --------------------------------------------------------------------------- #
# T011 — Validación ligera del payload
# --------------------------------------------------------------------------- #
def test_validation_accepts_valid_and_no_data_payloads():
    assert validate_payload(_payload()) == (True, "")
    assert validate_payload(_payload(status="no_data")) == (True, "")


@pytest.mark.parametrize(
    "payload, reason",
    [
        (None, "not_object"),
        ({"port": "/dev/ttyUSB0"}, "missing_keys"),
        ({**_payload(), "status": "bad"}, "bad_status"),
        ({**_payload(), "shape": [2]}, "bad_shape"),
        ({**_payload(), "age_seconds": -1}, "bad_age"),
        ({**_payload(), "iq": {"real": [[1.0]]}}, "bad_iq"),
        ({**_payload(), "amplitudes": [[1.0]]}, "bad_matrix"),
    ],
)
def test_validation_rejects_malformed_payloads(payload, reason):
    assert validate_payload(payload) == (False, reason)


def test_normalise_payload_coerces_json_values():
    payload = _payload()
    payload["timestamps"] = [100, 101]
    payload["warnings"] = ("a",)

    normalised = normalise_payload(payload)

    assert normalised["timestamps"] == [100.0, 101.0]
    assert normalised["warnings"] == ["a"]
    assert payload["timestamps"] == [100, 101]  # copia superficial, sin mutar


# --------------------------------------------------------------------------- #
# T016 — Guardas estáticas: sin controles de adquisición ni procesamiento
# --------------------------------------------------------------------------- #
def test_dash_sources_do_not_reference_acquisition_or_processing():
    dash_source = (VIEWS_DIR / "dash_app.py").read_text(encoding="utf-8").lower()
    runner_source = (VIEWS_DIR / "runner.py").read_text(encoding="utf-8").lower()

    forbidden = (
        "serial(",
        "send_settime",
        "send_reset",
        "reader",
        "acquisition",
        "compensate_agc",
        "hampel",
        "ssnr",
        "agc",
        "savitzky",
        "butter",
        "pipeline",
    )
    for needle in forbidden:
        assert needle not in dash_source
        assert needle not in runner_source


def test_layout_has_no_control_components():
    dash_source = (VIEWS_DIR / "dash_app.py").read_text(encoding="utf-8").lower()

    for needle in (
        "dcc.input",
        "html.button",
        "html.checklist",
        "html.radioitems",
        "dcc.upload",
    ):
        assert needle not in dash_source


def test_runner_binds_only_to_loopback():
    runner_source = (VIEWS_DIR / "runner.py").read_text(encoding="utf-8")

    assert 'host="127.0.0.1"' in runner_source
    assert "0.0.0.0" not in runner_source
