"""Prueba de concurrencia NFR-002: lecturas coherentes durante la ingesta.

Varios hilos productores hacen ``append`` mientras el hilo principal llama
``stats`` y ``snapshot``. No se mide tiempo: se verifica que no haya carreras
que rompan la estructura de la ventana ni produzcan valores inválidos.
"""
from __future__ import annotations

import math
import threading

import numpy as np
import pytest

from flask_serial.csi_frame import CsiFrame
from flask_serial.csi_window import CsiWindow

WINDOW_SIZE = 50
PRODUCERS = 4
FRAMES_PER_PRODUCER = 200


def _frame(timestamp: float) -> CsiFrame:
    subcarriers = np.full(4, 1.0 + 0j, dtype=np.complex64)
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


def test_concurrent_appends_and_reads_are_consistent():
    window = CsiWindow(size=WINDOW_SIZE)
    errors: list[BaseException] = []
    start_barrier = threading.Barrier(PRODUCERS + 1)

    def producer(base: float) -> None:
        try:
            start_barrier.wait(timeout=5.0)
            for index in range(FRAMES_PER_PRODUCER):
                window.append(_frame(base + index * 0.005))
        except BaseException as exc:  # pragma: no cover - solo en fallo real
            errors.append(exc)

    threads = [
        threading.Thread(target=producer, args=(10.0 * worker,))
        for worker in range(PRODUCERS)
    ]
    for thread in threads:
        thread.start()
    start_barrier.wait(timeout=5.0)

    reads = 0
    for _ in range(500):
        try:
            stats = window.stats
            assert 0 <= stats["buffered"] <= WINDOW_SIZE
            assert 0 <= stats["gap_count"] <= max(stats["buffered"] - 1, 0)
            assert math.isfinite(stats["rate_hz_effective"])
            assert stats["rate_hz_effective"] >= 0.0
            if stats["buffered"] > 0:
                assert window.snapshot() is not None
        except BaseException as exc:  # pragma: no cover - solo en fallo real
            errors.append(exc)
            break
        reads += 1
        if not any(thread.is_alive() for thread in threads):
            break

    for thread in threads:
        thread.join(timeout=5.0)

    assert not any(thread.is_alive() for thread in threads), "hilo productor colgado"
    assert not errors, f"errores durante lectura concurrente: {errors!r}"
    assert reads > 0, "no se realizó ninguna lectura concurrente"

    final = window.stats
    assert final["total_accepted"] == PRODUCERS * FRAMES_PER_PRODUCER
    assert final["buffered"] == WINDOW_SIZE
    assert 0 <= final["gap_count"] <= WINDOW_SIZE - 1
    assert math.isfinite(final["rate_hz_effective"])
    assert window.snapshot() is not None


def test_stats_are_internally_consistent_after_ingest():
    window = CsiWindow(size=WINDOW_SIZE)
    for index in range(WINDOW_SIZE):
        window.append(_frame(index * 0.01))

    stats = window.stats
    assert stats["buffered"] == stats["size"]
    assert stats["ready"] is True
    assert stats["rate_hz_effective"] == pytest.approx(100.0, abs=1e-6)
    assert stats["gap_count"] == 0
    assert stats["dt_mean_ms"] == 10.0
    assert stats["dt_std_ms"] == pytest.approx(0.0, abs=1e-9)
