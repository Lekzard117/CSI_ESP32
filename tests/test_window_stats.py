"""Pruebas de integración de métricas en ventana, worker y endpoint (WP02).

Usan frames sintéticos y el ``test_client`` de Flask con estado inyectado:
no abren puertos serie ni arrancan hilos de adquisición.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from flask_serial import create_app
from flask_serial import state as state_module
from flask_serial.acquisition import AcquisitionWorker
from flask_serial.csi_frame import CsiFrame
from flask_serial.csi_window import CsiWindow
from flask_serial.state import AppState

PORT = "/dev/ttyACM0"
METRIC_KEYS = (
    "rate_hz_effective",
    "dt_mean_ms",
    "dt_std_ms",
    "gap_count",
    "wrap_count",
)


def _frame(timestamp: float, value: float = 1.0) -> CsiFrame:
    subcarriers = np.full(4, value + 0j, dtype=np.complex64)
    return CsiFrame(
        timestamp=timestamp,
        source_mac="aa:bb:cc:dd:ee:ff",
        rssi=-50,
        local_timestamp=int(timestamp * 1_000_000),
        channel=1,
        noise_floor=-90,
        subcarriers=subcarriers,
        amplitudes=np.abs(subcarriers).astype(np.float32),
        n_valid=4,
        is_valid=True,
    )


class FakeReader:
    """Reader mínimo para ejercitar ``AcquisitionWorker.stats`` sin serie."""

    def __init__(self, port: str = PORT):
        self.port = port

    @property
    def is_connected(self) -> bool:
        return True


@pytest.fixture(autouse=True)
def restore_app_state():
    """Aísla el singleton global entre pruebas."""
    previous = state_module.app_state
    yield
    state_module.app_state = previous


def test_empty_window_reports_zeros():
    window = CsiWindow(size=10)
    stats = window.stats
    for key in METRIC_KEYS:
        assert key in stats
    assert stats["rate_hz_effective"] == 0.0
    assert stats["dt_mean_ms"] == 0.0
    assert stats["dt_std_ms"] == 0.0
    assert stats["gap_count"] == 0


def test_single_frame_reports_zeros():
    window = CsiWindow(size=10)
    window.append(_frame(1.0))
    stats = window.stats
    assert stats["buffered"] == 1
    assert stats["rate_hz_effective"] == 0.0
    assert stats["gap_count"] == 0


def test_full_uniform_window_metrics():
    window = CsiWindow(size=100)
    for i in range(100):
        window.append(_frame(i * 0.01))

    stats = window.stats
    assert stats["buffered"] == 100
    assert stats["ready"] is True
    assert stats["rate_hz_effective"] == pytest.approx(100.0, abs=1e-6)
    assert stats["dt_mean_ms"] == pytest.approx(10.0, abs=1e-9)
    assert stats["dt_std_ms"] == pytest.approx(0.0, abs=1e-9)
    assert stats["gap_count"] == 0


def test_rotation_uses_only_retained_frames():
    window = CsiWindow(size=3)
    for ts in (0.0, 0.1, 0.2):
        window.append(_frame(ts))

    window.append(_frame(1.2))

    stats = window.stats
    assert stats["buffered"] == 3
    # Frames retenidos: [0.1, 0.2, 1.2] -> (3-1)/1.1
    assert stats["rate_hz_effective"] == pytest.approx(2 / 1.1, abs=1e-9)
    assert stats["dt_mean_ms"] == pytest.approx(550.0, abs=1e-9)
    # 100 ms y 1000 ms: ambos superan el umbral de 40 ms.
    assert stats["gap_count"] == 2


def test_snapshot_unwraps_device_clock_reset():
    window = CsiWindow(size=10)
    for ts in (228.244, 228.249, 228.308, 0.219066, 0.224574):
        window.append(_frame(ts))

    snapshot = window.snapshot()

    assert np.all(np.diff(snapshot.timestamps) > 0)
    assert window.stats["rate_hz_effective"] > 0.0


def test_window_counts_gaps():
    window = CsiWindow(size=10)
    for ts in (0.0, 0.01, 0.06, 0.07):
        window.append(_frame(ts))

    stats = window.stats
    assert stats["gap_count"] == 1


def test_worker_stats_mirror_window_metrics():
    window = CsiWindow(size=10)
    for i in range(5):
        window.append(_frame(i * 0.02))
    worker = AcquisitionWorker(FakeReader(), window)

    worker_stats = worker.stats
    window_stats = window.stats

    for key in METRIC_KEYS:
        assert worker_stats[key] == window_stats[key]
    assert worker_stats["port"] == PORT
    assert worker_stats["alive"] is False
    assert math.isfinite(worker_stats["rate_hz_effective"])


def test_status_endpoint_exposes_metrics_in_windows_and_workers():
    app = create_app({"TESTING": True})
    state = AppState(window_size=10, n_subcarriers=53)
    state_module.app_state = state

    window = state.store.get_or_create(PORT)
    for i in range(5):
        window.append(_frame(i * 0.02))
    state.workers[PORT] = AcquisitionWorker(FakeReader(), window)

    response = app.test_client().get("/api/status")

    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok"

    for section in ("windows", "workers"):
        port_stats = body["state"][section][PORT]
        for key in METRIC_KEYS:
            assert key in port_stats, f"falta {key} en state.{section}"

    assert body["state"]["windows"][PORT]["rate_hz_effective"] == pytest.approx(
        50.0, abs=1e-6
    )
    assert body["state"]["workers"][PORT]["rate_hz_effective"] == pytest.approx(
        50.0, abs=1e-6
    )
    # Contrato aditivo: claves previas siguen presentes.
    for key in ("buffered", "ready", "size", "rejection_rate"):
        assert key in body["state"]["windows"][PORT]
    for key in ("frames_ingested", "frames_dropped"):
        assert key in body["state"]["workers"][PORT]
    # La adquisición ya no compensa AGC: no debe anunciar ese estado.
    assert "compensate_agc" not in body["state"]["workers"][PORT]


def test_status_endpoint_keeps_previous_contract_without_workers():
    app = create_app({"TESTING": True})
    state = AppState(window_size=10, n_subcarriers=53)
    state_module.app_state = state
    state.store.get_or_create(PORT)

    response = app.test_client().get("/api/status")

    assert response.status_code == 200
    body = response.get_json()
    assert body["state"]["workers"] == {}
    assert set(METRIC_KEYS).issubset(body["state"]["windows"][PORT])
