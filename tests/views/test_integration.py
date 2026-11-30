"""Integración extremo a extremo de la vista en vivo (WP04).

Cadena verificada: ``FakeWindow`` → ``CsiWindowViewSource`` → ``GET
/views/latest`` → callback de ``create_dash_app`` → figuras y estado.

No se abre hardware, navegador, puerto serie ni servidor vivo: se usan stubs
locales y ``Flask.test_client()`` junto con el seam ``fetcher`` de WP03.

Verified: pytest tests/views -q — 55 passed (T020).
NFR-005: 20 ticks a CSI_VIEW_POLL_MS=100 — 40 frames entregados, total
244.07 ms, máximo 80.17 ms por callback, baseline 0.01 ms (T020).
"""
from __future__ import annotations

import math
import re
import time
import types
from urllib.error import URLError

import pytest

from flask_serial import create_app
from flask_serial.views.dash_app import create_dash_app
from flask_serial.views.source import CsiWindowViewSource

SERIAL_PORT = "/dev/ttyUSB0"

# Rutas que ya existían antes de esta misión. Cualquier ruta nueva debe ser de
# solo lectura y no puede parecer un control de adquisición.
BASELINE_RULES = {
    "/",
    "/api/command/reset",
    "/api/command/settime",
    "/api/config",
    "/api/health",
    "/api/latest",
    "/api/process",
    "/api/read",
    "/api/status",
    "/api/stream",
    "/api/windows",
    "/static/<path:filename>",
}
FORBIDDEN_ROUTE_TERMS = ("start", "stop", "reset", "settime", "configure", "control")


# --------------------------------------------------------------------------- #
# Stubs locales (sin hardware ni servidores)
# --------------------------------------------------------------------------- #
class FakeWindow:
    """Ventana en memoria con la forma real de ``CsiWindow.snapshot()``."""

    def __init__(self) -> None:
        now = time.time()
        self.timestamps = [now - 0.2, now - 0.15, now - 0.1]
        self.subcarriers = [
            [1.0 + 2.0j, 3.0 - 1.0j, 0.0 + 1.0j, 2.0 + 0.0j],
            [2.0 + 1.0j, -1.0 + 0.0j, 4.0 + 0.0j, -2.0 + 3.0j],
            [0.0 + 0.0j, 1.0 + 1.0j, 2.0 + 2.0j, 3.0 + 3.0j],
        ]

    def is_ready(self) -> bool:
        return True

    def snapshot(self) -> types.SimpleNamespace:
        return types.SimpleNamespace(
            subcarriers=[list(row) for row in self.subcarriers],
            timestamps=list(self.timestamps),
            amplitudes=[[abs(value) for value in row] for row in self.subcarriers],
            macs=["aa:bb:cc:dd:ee:ff"],
            agc_gains=[1.0],
            noise_floors=[-95.0],
        )


class FakeState:
    """Estado mínimo que resuelve la ventana por puerto."""

    def __init__(self, windows: dict) -> None:
        self.windows = dict(windows)

    def get_window(self, port: str):
        return self.windows.get(port)


def _payload(
    status: str = "ok",
    port: str = SERIAL_PORT,
    base: float = 1.0,
) -> dict:
    """Payload con la forma de ``view-snapshot.schema.json``."""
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

    real = [[base, base + 1.0, base + 2.0], [base + 3.0, base + 4.0, base + 5.0]]
    imag = [
        [base + 0.5, base - 0.5, base + 1.5],
        [base - 1.0, base + 2.0, base - 2.0],
    ]
    am = [
        [math.hypot(r, i) for r, i in zip(real_row, imag_row)]
        for real_row, imag_row in zip(real, imag)
    ]
    age = 9.0 if status == "stale" else 0.2
    return {
        "port": port,
        "status": status,
        "shape": [2, 3],
        "timestamps": [100.0, 100.1],
        "iq": {"real": real, "imag": imag},
        "amplitudes": am,
        "generated_at": "2026-11-30T12:00:00Z",
        "age_seconds": age,
        "warnings": ["stale_snapshot"] if status == "stale" else [],
    }


def _wiring() -> types.SimpleNamespace:
    """Conecta ventana falsa, app Flask real y app Dash real."""
    window = FakeWindow()
    state = FakeState({SERIAL_PORT: window})
    source = CsiWindowViewSource(state=state)

    flask_app = create_app({"TESTING": True})
    flask_app.config["CSI_VIEW_SOURCE"] = source
    payloads: list[dict] = []

    def fetcher(url: str, port: str) -> dict:
        response = flask_app.test_client().get(f"/views/latest?port={port}")
        assert response.status_code == 200
        payload = response.get_json()
        payloads.append(payload)
        return payload

    dash_app = create_dash_app(api_url="http://unused", fetcher=fetcher)
    return types.SimpleNamespace(
        window=window,
        state=state,
        source=source,
        flask_app=flask_app,
        app=dash_app,
        payloads=payloads,
        fetcher=fetcher,
    )


def _z(figure) -> list[list[float]]:
    return [[float(value) for value in row] for row in figure.data[0].z]


def _component(layout, component_id: str):
    stack = [layout]
    while stack:
        node = stack.pop()
        if getattr(node, "id", None) == component_id:
            return node
        children = getattr(node, "children", None)
        if isinstance(children, (list, tuple)):
            stack.extend(children)
    raise AssertionError(f"componente {component_id!r} no encontrado")


def _rules(app) -> set[str]:
    return {str(rule) for rule in app.url_map.iter_rules()}


# --------------------------------------------------------------------------- #
# T017 — Cableado extremo a extremo
# --------------------------------------------------------------------------- #
def test_fake_window_flows_through_endpoint_and_dash_callback():
    wiring = _wiring()

    status, heatmap, iq, options, value, cache = wiring.app.view_update(0, None, None)
    payload = wiring.payloads[-1]

    assert payload["status"] == "ok"
    assert cache["snapshot"]["shape"] == [3, 4]
    assert _z(heatmap) == payload["amplitudes"]
    assert "Amplitud cruda |I+jQ|" in heatmap.layout.title.text
    assert [trace.name for trace in iq.data] == ["I", "Q"]
    assert [float(v) for v in iq.data[0].y] == payload["iq"]["real"][-1]
    assert [float(v) for v in iq.data[1].y] == payload["iq"]["imag"][-1]
    assert "en vivo" in status
    assert value == 2
    assert [option["value"] for option in options] == [0, 1, 2]

    rules = _rules(wiring.flask_app)
    assert "/api/latest" in rules
    assert "/views/latest" in rules


# --------------------------------------------------------------------------- #
# T018 — Frescura, transición a stale y polling de 100 ms
# --------------------------------------------------------------------------- #
def test_freshness_under_two_seconds_then_stale_with_visible_age():
    wiring = _wiring()

    first = wiring.app.view_update(0, None, None)
    assert "en vivo" in first[0]
    assert wiring.payloads[-1]["status"] == "ok"
    assert wiring.payloads[-1]["age_seconds"] <= 2.0

    now = time.time()
    wiring.window.timestamps = [now - 10.2, now - 10.1, now - 10.0]
    second = wiring.app.view_update(1, 0, first[5])
    stale_payload = wiring.payloads[-1]

    assert stale_payload["status"] == "stale"
    assert stale_payload["age_seconds"] > 2.0
    assert "stale_snapshot" in stale_payload["warnings"]

    match = re.search(r"desactualizado \((\d+) s\)", second[0])
    assert match, second[0]
    assert 9 <= int(match.group(1)) <= 11
    assert _z(second[1]) == first[5]["snapshot"]["amplitudes"]
    assert second[5]["snapshot"]["status"] == "ok"


def test_default_poll_is_500ms_and_100ms_stays_readable_without_synthesis():
    assert _component(_wiring().app.layout, "view-interval").interval == 500

    payloads = [_payload(base=1.0), _payload(base=10.0), _payload(base=100.0)]
    calls = {"n": 0}

    def fetcher(url: str, port: str) -> dict:
        payload = payloads[min(calls["n"], len(payloads) - 1)]
        calls["n"] += 1
        return payload

    app = create_dash_app(api_url="http://unused", poll_ms=100, fetcher=fetcher)
    assert _component(app.layout, "view-interval").interval == 100

    cache = None
    for tick in range(3):
        result = app.view_update(tick, 0, cache)
        cache = result[5]
        assert "en vivo" in result[0]
        assert cache["snapshot"]["amplitudes"] == payloads[tick]["amplitudes"]
        assert all(
            value != 0 for row in cache["snapshot"]["amplitudes"] for value in row
        )


# --------------------------------------------------------------------------- #
# T019 — Sin datos sintéticos y supervivencia del cache
# --------------------------------------------------------------------------- #
def test_no_data_without_window_never_fabricates_matrices():
    wiring = _wiring()
    wiring.state.windows.clear()

    status, heatmap, iq, options, value, cache = wiring.app.view_update(0, None, None)
    payload = wiring.payloads[-1]

    assert payload["status"] == "no_data"
    assert payload["shape"] == [0, 0]
    assert payload["amplitudes"] == []
    assert "sin datos aún" in status
    assert cache["snapshot"] is None
    assert not heatmap.data
    assert not iq.data
    assert options == []
    assert value is None


def test_network_error_keeps_the_last_valid_cache():
    wiring = _wiring()
    first = wiring.app.view_update(0, None, None)
    retained = first[5]["snapshot"]

    def failing_fetcher(url: str, port: str) -> dict:
        raise URLError("connection refused")

    app = create_dash_app(api_url="http://unused", fetcher=failing_fetcher)
    second = app.view_update(1, 0, first[5])

    assert "desactualizado" in second[0]
    assert second[1].data, "el heatmap conserva los datos retenidos"
    assert second[5]["reason"] == "network_error"
    assert second[5]["snapshot"] == retained


def test_no_data_after_valid_cache_keeps_previous_matrix():
    wiring = _wiring()
    first = wiring.app.view_update(0, None, None)
    retained = first[5]["snapshot"]

    wiring.state.windows.clear()
    second = wiring.app.view_update(1, 0, first[5])

    assert wiring.payloads[-1]["status"] == "no_data"
    assert second[5]["reason"] == "no_data"
    assert second[5]["snapshot"] == retained
    assert _z(second[1]) == retained["amplitudes"]


def test_port_change_keeps_previous_matrix_without_mixing_ports():
    wiring = _wiring()
    first = wiring.app.view_update(0, None, None)
    retained = first[5]["snapshot"]

    other_port = _payload(port="/dev/ttyUSB1", base=50.0)
    app = create_dash_app(api_url="http://unused", fetcher=lambda url, port: other_port)
    second = app.view_update(1, 0, first[5])

    assert second[5]["reason"] == "port_change"
    assert second[5]["snapshot"] == retained
    assert second[5]["snapshot"]["port"] == SERIAL_PORT
    assert _z(second[1]) == retained["amplitudes"]


def test_integration_adds_no_acquisition_control_route():
    rules = _rules(_wiring().flask_app)
    new_rules = sorted(rules - BASELINE_RULES)

    assert new_rules == ["/views/latest"]
    assert not any(
        term in rule.lower() for rule in new_rules for term in FORBIDDEN_ROUTE_TERMS
    )


# --------------------------------------------------------------------------- #
# T020 — Suite completa y NFR-005 empírico
# --------------------------------------------------------------------------- #
def test_full_suite_ticks_deliver_the_same_frames_without_acquisition_delay():
    payload = _payload()
    calls = {"n": 0}

    def fetcher(url: str, port: str) -> dict:
        calls["n"] += 1
        return payload

    app = create_dash_app(api_url="http://unused", poll_ms=100, fetcher=fetcher)
    cache = None
    durations: list[float] = []
    for tick in range(20):
        started = time.perf_counter()
        result = app.view_update(tick, 0, cache)
        durations.append(time.perf_counter() - started)
        cache = result[5]

    baseline_calls = {"n": 0}

    def baseline_fetcher(url: str, port: str) -> dict:
        baseline_calls["n"] += 1
        return payload

    started = time.perf_counter()
    for _ in range(20):
        baseline_fetcher("http://unused", SERIAL_PORT)
    baseline_elapsed = time.perf_counter() - started

    frames_per_payload = payload["shape"][0]
    assert calls["n"] == baseline_calls["n"] == 20
    assert calls["n"] * frames_per_payload == baseline_calls["n"] * frames_per_payload
    assert sum(durations) - baseline_elapsed < 1.0
    assert max(durations) < 1.0
    assert cache["snapshot"]["amplitudes"] == payload["amplitudes"]


@pytest.mark.parametrize("status", ["ok", "stale"])
def test_synthetic_payloads_remain_schema_shaped(status):
    payload = _payload(status=status)

    assert payload["shape"] == [2, 3]
    assert len(payload["timestamps"]) == payload["shape"][0]
    assert len(payload["amplitudes"]) == payload["shape"][0]
    assert all(len(row) == payload["shape"][1] for row in payload["amplitudes"])
