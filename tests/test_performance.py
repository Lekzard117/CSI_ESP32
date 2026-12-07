"""Prueba de rendimiento NFR-001: métricas y JSON de ``/api/latest`` < 5 ms.

No arranca Flask ni abre puertos: mide las dos operaciones de la ruta crítica
sobre una ventana sembrada de 100 frames.
"""
from __future__ import annotations

import json
import statistics
import time

import numpy as np
import pytest

from flask_serial.csi_frame import CsiFrame
from flask_serial.csi_window import CsiWindow
from flask_serial.timing import temporal_metrics

BUDGET_MS = 5.0
REPEATS = 7
WINDOW_SIZE = 100


def _frame(timestamp: float) -> CsiFrame:
    subcarriers = np.full(53, 1.0 + 0.5j, dtype=np.complex64)
    return CsiFrame(
        timestamp=timestamp,
        source_mac="aa:bb:cc:dd:ee:ff",
        rssi=-45,
        local_timestamp=int(timestamp * 1_000_000),
        channel=1,
        noise_floor=-92,
        subcarriers=subcarriers,
        amplitudes=np.abs(subcarriers).astype(np.float32),
        n_valid=53,
        is_valid=True,
    )


def _seeded_window() -> CsiWindow:
    window = CsiWindow(size=WINDOW_SIZE, n_subcarriers=53)
    for i in range(WINDOW_SIZE):
        window.append(_frame(1000.0 + i * 0.01))
    return window


def _measure(operation) -> float:
    """Mediana en milisegundos de ``operation`` (mejor de varias corridas)."""
    samples = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - start) * 1000.0)
    return statistics.median(samples)


def test_temporal_metrics_under_budget():
    window = _seeded_window()
    timestamps = window.snapshot().timestamps.tolist()

    elapsed = _measure(lambda: temporal_metrics(timestamps))

    assert elapsed < BUDGET_MS, f"temporal_metrics tardó {elapsed:.3f} ms"


def test_latest_payload_json_under_budget():
    window = _seeded_window()
    snap = window.snapshot()

    def build_payload() -> str:
        payload = {
            "port": "/dev/ttyACM0",
            "shape": list(snap.shape),
            "timestamps": snap.timestamps.tolist(),
            "rssi": snap.rssi.tolist(),
            "macs": snap.macs,
            "amplitudes": snap.amplitudes.tolist(),
            "agc_gains": snap.agc_gains.tolist(),
            "noise_floors": snap.noise_floors.tolist(),
        }
        return json.dumps(payload)

    elapsed = _measure(build_payload)

    assert elapsed < BUDGET_MS, f"payload de /api/latest tardó {elapsed:.3f} ms"


def test_metrics_stay_correct_at_window_scale():
    window = _seeded_window()
    stats = window.stats
    assert stats["rate_hz_effective"] == pytest.approx(100.0, abs=1e-6)
    assert stats["gap_count"] == 0
    assert stats["buffered"] == WINDOW_SIZE
