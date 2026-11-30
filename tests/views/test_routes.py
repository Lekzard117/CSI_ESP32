"""Pruebas de contrato para ``GET /views/latest`` (WP02).

No levantan hardware ni un proceso Dash: usan ``FakeViewSource`` y el
``test_client`` de Flask. La validación de esquema es local y mínima para no
introducir ``jsonschema`` como dependencia de pruebas.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pytest

from flask_serial import create_app
from flask_serial.views import FreshnessStatus, IqMatrix, ViewSnapshot

REQUIRED_KEYS = {
    "port",
    "status",
    "shape",
    "timestamps",
    "iq",
    "amplitudes",
    "generated_at",
    "age_seconds",
    "warnings",
}

SCHEMA_PATH = (
    Path(__file__).parents[2]
    / "kitty-specs"
    / "vista-dash-en-vivo-flask-serial-01M8G9KT"
    / "contracts"
    / "view-snapshot.schema.json"
)

FORBIDDEN_VIEW_TERMS = ("start", "stop", "reset", "settime", "configure", "control")


def _snapshot(status: FreshnessStatus, port: str = "/dev/ttyUSB0") -> ViewSnapshot:
    """Construye un DTO válido para cada estado del contrato."""
    if status is FreshnessStatus.NO_DATA:
        return ViewSnapshot(
            port=port,
            status=status,
            shape=(0, 0),
            timestamps=(),
            iq=IqMatrix((), ()),
            amplitudes=(),
            generated_at=datetime.now(timezone.utc),
            age_seconds=0.0,
            warnings=("no_window",),
        )

    age = 9.0 if status is FreshnessStatus.STALE else 0.5
    csi = [[1.0 + 2.0j, 3.0 - 1.0j], [0.0 + 0.0j, 4.0 + 4.0j]]
    return ViewSnapshot(
        port=port,
        status=status,
        shape=(2, 2),
        timestamps=(100.0, 100.1),
        iq=IqMatrix(
            real=tuple(tuple(float(v.real) for v in row) for row in csi),
            imag=tuple(tuple(float(v.imag) for v in row) for row in csi),
        ),
        amplitudes=tuple(tuple(abs(v) for v in row) for row in csi),
        generated_at=datetime.now(timezone.utc),
        age_seconds=age,
        warnings=("stale_snapshot",) if status is FreshnessStatus.STALE else (),
    )


class FakeViewSource:
    """Fuente inyectable que registra los puertos solicitados."""

    def __init__(self, *snapshots: ViewSnapshot) -> None:
        self._queue = list(snapshots)
        self.ports: list[str] = []

    def get_snapshot(self, port: str) -> ViewSnapshot:
        self.ports.append(port)
        if len(self._queue) > 1:
            return self._queue.pop(0)
        return self._queue[0]


@pytest.fixture
def app():
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()


def _install(app, *snapshots: ViewSnapshot) -> FakeViewSource:
    fake = FakeViewSource(*snapshots)
    app.config["CSI_VIEW_SOURCE"] = fake
    return fake


def _assert_schema(payload: dict) -> None:
    """Validador local mínimo alineado con ``view-snapshot.schema.json``."""
    assert set(payload) == REQUIRED_KEYS
    assert isinstance(payload["port"], str) and payload["port"]
    assert payload["status"] in {"no_data", "warming_up", "ok", "stale"}
    assert isinstance(payload["shape"], list) and len(payload["shape"]) == 2
    assert all(isinstance(v, int) and v >= 0 for v in payload["shape"])
    assert isinstance(payload["timestamps"], list)
    assert all(isinstance(v, (int, float)) for v in payload["timestamps"])
    assert set(payload["iq"]) == {"real", "imag"}
    for axis in ("real", "imag"):
        assert all(
            isinstance(value, (int, float))
            for row in payload["iq"][axis]
            for value in row
        )
    assert all(
        isinstance(value, (int, float))
        for row in payload["amplitudes"]
        for value in row
    )
    parsed = datetime.fromisoformat(payload["generated_at"].replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    assert isinstance(payload["age_seconds"], (int, float))
    assert payload["age_seconds"] >= 0
    assert isinstance(payload["warnings"], list)

    if payload["status"] == "ok":
        assert len(payload["timestamps"]) >= 1
        assert payload["age_seconds"] <= 2


# --------------------------------------------------------------------------- #
# T009 — Contrato JSON y estados
# --------------------------------------------------------------------------- #
def test_default_port_and_required_keys(app, client):
    fake = _install(app, _snapshot(FreshnessStatus.OK))

    response = client.get("/views/latest")

    assert response.status_code == 200
    payload = response.get_json()
    _assert_schema(payload)
    assert fake.ports == ["/dev/ttyUSB0"]
    assert payload["port"] == "/dev/ttyUSB0"


def test_explicit_port_is_forwarded_verbatim(app, client):
    fake = _install(app, _snapshot(FreshnessStatus.OK, port="/dev/ttyUSB9"))

    response = client.get("/views/latest?port=/dev/ttyUSB9")

    assert response.status_code == 200
    assert fake.ports == ["/dev/ttyUSB9"]
    assert response.get_json()["port"] == "/dev/ttyUSB9"


@pytest.mark.parametrize(
    "status",
    [
        FreshnessStatus.NO_DATA,
        FreshnessStatus.WARMING_UP,
        FreshnessStatus.OK,
        FreshnessStatus.STALE,
    ],
)
def test_every_status_is_a_normal_200_payload(app, client, status):
    _install(app, _snapshot(status))

    response = client.get("/views/latest")

    assert response.status_code == 200
    payload = response.get_json()
    _assert_schema(payload)
    assert payload["status"] == status.value


def test_complex_vector_is_serialized_as_numeric_lists(app, client):
    _install(app, _snapshot(FreshnessStatus.OK))

    payload = client.get("/views/latest").get_json()

    real = payload["iq"]["real"]
    imag = payload["iq"]["imag"]
    assert isinstance(real, list) and isinstance(imag, list)
    assert all(isinstance(value, (int, float)) for row in real for value in row)
    assert all(isinstance(value, (int, float)) for row in imag for value in row)
    json.dumps(payload)  # no queda ningún objeto complejo


def test_blank_port_is_rejected_with_404(client):
    response = client.get("/views/latest?port=%20")

    assert response.status_code == 404
    assert response.get_json() == {"error": "empty port"}


# --------------------------------------------------------------------------- #
# T007 — CORS restringido al origen local de Dash
# --------------------------------------------------------------------------- #
def test_cors_allows_local_dash_origin(app, client):
    _install(app, _snapshot(FreshnessStatus.OK))

    response = client.get("/views/latest", headers={"Origin": "http://localhost:8050"})

    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:8050"
    assert response.headers.get("Access-Control-Allow-Credentials") != "true"


def test_cors_rejects_foreign_origin(app, client):
    _install(app, _snapshot(FreshnessStatus.OK))

    response = client.get("/views/latest", headers={"Origin": "http://evil.example"})

    assert "Access-Control-Allow-Origin" not in response.headers
    assert response.headers.get("Access-Control-Allow-Credentials") != "true"


def test_cors_does_not_apply_to_api_routes(app, client):
    response = client.get("/api/health", headers={"Origin": "http://localhost:8050"})

    assert "Access-Control-Allow-Origin" not in response.headers


# --------------------------------------------------------------------------- #
# T010 — Regresión: /api/latest intacto y sin rutas de control nuevas
# --------------------------------------------------------------------------- #
def test_api_latest_keeps_its_endpoint(app):
    rules = {str(rule): rule.endpoint for rule in app.url_map.iter_rules()}

    assert rules.get("/api/latest") == "processing.latest"


def test_views_latest_is_the_only_new_rule(app):
    baseline = {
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
    rules = {str(rule) for rule in app.url_map.iter_rules()}

    assert rules - baseline == {"/views/latest"}


def test_view_routes_add_no_acquisition_control(app):
    baseline = {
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
    new_rules = [
        str(rule) for rule in app.url_map.iter_rules() if str(rule) not in baseline
    ]

    assert new_rules == ["/views/latest"]
    assert not any(
        term in path.lower()
        for path in new_rules
        for term in FORBIDDEN_VIEW_TERMS
    )


def test_processing_source_keeps_its_metadata_contract():
    source = (
        Path(__file__).parents[2] / "src" / "flask_serial" / "routes" / "processing.py"
    ).read_text(encoding="utf-8")

    assert "def latest()" in source
    for key in ("shape", "timestamps", "rssi", "macs", "amplitudes", "agc_gains", "noise_floors"):
        assert key in source
    assert "subcarriers" not in source


def test_view_routes_source_does_not_couple_to_acquisition():
    source = (
        Path(__file__).parents[2] / "src" / "flask_serial" / "views" / "routes.py"
    ).read_text(encoding="utf-8")

    forbidden = (
        "import serial",
        "flask_serial.reader",
        "flask_serial.commands",
        "send_settime(",
        "send_reset(",
    )
    for needle in forbidden:
        assert needle not in source


def test_schema_file_declares_the_same_required_keys():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    assert set(schema["required"]) == REQUIRED_KEYS
    assert urlparse(schema["$id"]).scheme == "https"
