"""Pruebas de la capa de datos de la vista en vivo.

Usa stubs locales: no abre puerto serial, no importa Flask ni Dash.
"""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from flask_serial.views import FreshnessStatus, IqMatrix, ViewSnapshot, ViewSource
from flask_serial.views.source import STALE_AFTER_SECONDS, CsiWindowViewSource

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


class StubWindow:
    """Window mínimo con snapshot() e is_ready() controlables."""

    def __init__(self, csi, timestamps, ready=True, size=None):
        self._snapshot = SimpleNamespace(
            subcarriers=np.asarray(csi),
            amplitudes=np.abs(np.asarray(csi)),
            timestamps=list(timestamps),
            macs=[None] * len(timestamps),
        )
        self._ready = ready
        self.size = size if size is not None else len(timestamps)

    def snapshot(self):
        return self._snapshot

    def is_ready(self):
        return self._ready


class StubState:
    def __init__(self, window):
        self.window = window

    def get_window(self, port):
        return self.window


def _source(csi, timestamps, ready=True, size=None):
    window = StubWindow(csi, timestamps, ready=ready, size=size)
    return CsiWindowViewSource(state=StubState(window)), window


def _assert_json(dto):
    payload = dto.to_dict()
    assert set(payload) == REQUIRED_KEYS
    json.dumps(payload)
    parsed = datetime.fromisoformat(payload["generated_at"].replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    return payload


def test_ok_derives_iq_and_raw_amplitude_from_published_vector():
    csi = np.array([[1 + 2j, 3 - 1j, 0 + 4j], [5 + 0j, 6 + 8j, 7 - 7j]], dtype=np.complex64)
    timestamps = [time.time() - 0.1, time.time() - 0.05]
    source, _ = _source(csi, timestamps)

    dto = source.get_snapshot("/dev/ttyUSB0")
    payload = _assert_json(dto)

    assert dto.status is FreshnessStatus.OK
    assert dto.shape == (2, 3)
    assert payload["port"] == "/dev/ttyUSB0"
    assert payload["status"] == "ok"
    assert len(payload["timestamps"]) == 2
    np.testing.assert_allclose(payload["iq"]["real"], np.real(csi))
    np.testing.assert_allclose(payload["iq"]["imag"], np.imag(csi))
    np.testing.assert_allclose(payload["amplitudes"], np.abs(csi))
    assert payload["age_seconds"] >= 0


def test_no_data_when_state_has_no_window():
    source = CsiWindowViewSource(state=StubState(None))

    dto = source.get_snapshot("/dev/ttyUSB0")
    payload = _assert_json(dto)

    assert dto.status is FreshnessStatus.NO_DATA
    assert dto.shape == (0, 0)
    assert payload["age_seconds"] == 0
    assert "no_window" in payload["warnings"]
    assert payload["iq"] == {"real": [], "imag": []}
    assert payload["amplitudes"] == []


def test_warming_up_keeps_real_frames_without_padding():
    csi = np.array([[1 + 1j, 2 + 2j, 3 + 3j], [4 + 4j, 5 + 5j, 6 + 6j]], dtype=np.complex64)
    timestamps = [time.time() - 0.2, time.time() - 0.1]
    source, _ = _source(csi, timestamps, ready=False, size=5)

    dto = source.get_snapshot("")
    payload = _assert_json(dto)

    assert dto.status is FreshnessStatus.WARMING_UP
    assert dto.shape == (2, 3)
    assert payload["port"] == "/dev/ttyUSB0"
    assert len(payload["amplitudes"]) == 2
    assert all(len(row) == 3 for row in payload["amplitudes"])
    assert dto.warnings == ()


def test_stale_when_published_snapshot_is_old():
    csi = np.array([[1 + 1j, 2 + 2j]], dtype=np.complex64)
    timestamps = [time.time() - (STALE_AFTER_SECONDS + 8)]
    source, _ = _source(csi, timestamps)

    dto = source.get_snapshot("/dev/ttyUSB0")
    payload = _assert_json(dto)

    assert dto.status is FreshnessStatus.STALE
    assert dto.age_seconds > STALE_AFTER_SECONDS
    assert "stale_snapshot" in payload["warnings"]
    np.testing.assert_allclose(payload["amplitudes"], np.abs(csi))


def test_lag_mismatch_is_no_data_and_never_fabricates_matrix():
    csi = np.array([[1 + 1j, 2 + 2j], [3 + 3j, 4 + 4j]], dtype=np.complex64)
    timestamps = [time.time() - 0.1]
    source, _ = _source(csi, timestamps)

    dto = source.get_snapshot("/dev/ttyUSB0")
    payload = _assert_json(dto)

    assert dto.status is FreshnessStatus.NO_DATA
    assert dto.shape == (0, 0)
    assert "lag_mismatch" in payload["warnings"]
    assert payload["amplitudes"] == []
    assert payload["iq"] == {"real": [], "imag": []}


def test_non_monotonic_and_future_timestamp_warnings():
    now = time.time()
    csi = np.array([[1 + 1j, 2 + 2j], [3 + 3j, 4 + 4j]], dtype=np.complex64)

    backward, _ = _source(csi, [now - 1.0, now - 2.0])
    dto = backward.get_snapshot("/dev/ttyUSB0")
    assert "non_monotonic_timestamps" in dto.warnings

    forward, _ = _source(csi, [now + 30.0, now + 31.0])
    dto = forward.get_snapshot("/dev/ttyUSB0")
    assert "timestamp_in_future" in dto.warnings
    assert dto.age_seconds == 0
    _assert_json(dto)


def test_injected_state_and_future_source_protocol_seam():
    csi = np.array([[1 + 1j, 2 + 2j]], dtype=np.complex64)
    source, _ = _source(csi, [time.time() - 0.01])
    assert source.get_snapshot("/dev/ttyUSB1").port == "/dev/ttyUSB1"

    class FutureSource:
        def get_snapshot(self, port: str) -> ViewSnapshot:
            return ViewSnapshot(
                port=port,
                status=FreshnessStatus.NO_DATA,
                shape=(0, 0),
                timestamps=(),
                iq=IqMatrix((), ()),
                amplitudes=(),
                generated_at=datetime.now(),
                age_seconds=0.0,
                warnings=(),
            )

    assert isinstance(FutureSource(), ViewSource)


def test_source_contains_no_processing_calls():
    source_text = (
        Path(__file__).parents[2] / "src" / "flask_serial" / "views" / "source.py"
    ).read_text(encoding="utf-8").lower()
    for forbidden in ("agc", "hampel", "ssnr", "pipeline"):
        assert forbidden not in source_text
