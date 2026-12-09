"""Pruebas del cálculo puro de métricas temporales (WP01).

No abren puertos serie ni dependen del reloj del host: todos los timestamps
son sintéticos salvo el caso de ``ejemplo4.txt``, que se omite si falta.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from flask_serial.timing import (
    GAP_THRESHOLD_MS,
    temporal_metrics,
    unwrap_timestamps,
)

REPO_ROOT = Path(__file__).parents[1]
EJEMPLO4 = REPO_ROOT / "ejemplo4.txt"

# Valores de referencia calculados con statistics.fmean / pstdev.
UNIFORM_100 = [i * 0.090909 for i in range(100)]
BIMODAL_FIELD = [0.0]
for _dt in [0.005] * 55 + [0.049441] * 25 + [0.010] * 19:
    BIMODAL_FIELD.append(BIMODAL_FIELD[-1] + _dt)


def test_empty_sequence_returns_zeros():
    assert temporal_metrics([]) == {
        "rate_hz_effective": 0.0,
        "dt_mean_ms": 0.0,
        "dt_std_ms": 0.0,
        "gap_count": 0,
        "wrap_count": 0,
    }


def test_single_frame_returns_zeros():
    assert temporal_metrics([12.34]) == {
        "rate_hz_effective": 0.0,
        "dt_mean_ms": 0.0,
        "dt_std_ms": 0.0,
        "gap_count": 0,
        "wrap_count": 0,
    }


def test_identical_timestamps_do_not_raise():
    metrics = temporal_metrics([5.0, 5.0, 5.0])
    assert metrics["rate_hz_effective"] == 0.0
    assert metrics["dt_mean_ms"] == 0.0
    assert metrics["dt_std_ms"] == 0.0
    assert metrics["gap_count"] == 0


def test_non_monotonic_timestamps_do_not_raise():
    metrics = temporal_metrics([0.0, 0.2, 0.1])
    # El span usa extremos; el desorden no rompe el cálculo.
    assert metrics["rate_hz_effective"] == pytest.approx(20.0, abs=1e-9)
    assert math.isfinite(metrics["dt_mean_ms"])
    assert math.isfinite(metrics["dt_std_ms"])


def test_wrap_is_unwrapped_and_keeps_rate_positive():
    # Captura DataIQ: el contador del ESP32 vuelve a ~0 tras 228 s.
    wrapped = [228.244, 228.249, 228.308, 0.219066, 0.224574]

    unwrapped = unwrap_timestamps(wrapped)

    assert unwrapped == sorted(unwrapped)
    assert unwrapped[3] == pytest.approx(228.408, abs=1e-9)

    metrics = temporal_metrics(wrapped)
    assert metrics["rate_hz_effective"] > 0.0
    assert math.isfinite(metrics["rate_hz_effective"])
    assert metrics["dt_mean_ms"] > 0.0
    assert metrics["dt_std_ms"] >= 0.0
    # El salto de wrap se trata como un hueco de 100 ms, no como un dt negativo.
    assert metrics["gap_count"] == 2
    assert metrics["wrap_count"] == 1


def test_wrap_uses_recent_cadence_when_available():
    # Tres intervalos regulares de 10 ms permiten estimar el salto del wrap.
    wrapped = [10.0, 10.01, 10.02, 10.03, 0.5, 0.51]

    unwrapped = unwrap_timestamps(wrapped)

    assert unwrapped[4] == pytest.approx(10.04, abs=1e-9)
    assert unwrapped[5] == pytest.approx(10.05, abs=1e-9)
    assert unwrapped == sorted(unwrapped)
    assert temporal_metrics(wrapped)["wrap_count"] == 1


def test_multiple_wraps_are_counted():
    # Tras el primer reinicio el contador vuelve a subir; un segundo reinicio
    # posterior también se detecta.
    wrapped = [10.0, 10.01, 10.02, 10.03, 0.5, 10.5, 20.5, 30.5, 0.1, 0.11]

    unwrapped = unwrap_timestamps(wrapped)

    assert unwrapped == sorted(unwrapped)
    assert temporal_metrics(wrapped)["wrap_count"] == 2


def test_small_out_of_order_is_not_treated_as_wrap():
    # El jitter normal no es un reinicio de reloj: se deja intacto.
    assert unwrap_timestamps([0.0, 0.2, 0.1]) == [0.0, 0.2, 0.1]


def test_rate_uses_n_minus_one_intervals():
    # 3 frames cubren 2 intervalos: (3-1)/0.2 = 10 Hz. Con n/span daría 15.
    metrics = temporal_metrics([0.0, 0.1, 0.2])
    assert metrics["rate_hz_effective"] == pytest.approx(10.0, abs=1e-9)
    assert metrics["dt_mean_ms"] == pytest.approx(100.0, abs=1e-9)
    assert metrics["dt_std_ms"] == pytest.approx(0.0, abs=1e-9)


def test_gap_threshold_is_strict():
    # Exactamente 40 ms no cuenta; un pelo por encima sí.
    exact = temporal_metrics([0.0, 0.04, 0.08])
    assert exact["gap_count"] == 0

    above = temporal_metrics([0.0, 0.040001, 0.080002])
    assert above["gap_count"] == 2


def test_uniform_fast_cadence_has_no_gaps():
    timestamps = [i * 0.01 for i in range(100)]
    metrics = temporal_metrics(timestamps)
    assert metrics["rate_hz_effective"] == pytest.approx(100.0, abs=1e-6)
    assert metrics["dt_mean_ms"] == pytest.approx(10.0, abs=1e-9)
    assert metrics["gap_count"] == 0


def test_uniform_eleven_hz_matches_expected():
    metrics = temporal_metrics(UNIFORM_100)
    assert metrics["rate_hz_effective"] == pytest.approx(11.0, abs=1e-3)
    assert metrics["dt_mean_ms"] == pytest.approx(90.909, abs=1e-3)
    assert metrics["dt_std_ms"] == pytest.approx(0.0, abs=1e-6)
    # Todos los intervalos de ~90.9 ms superan el umbral de 40 ms.
    assert metrics["gap_count"] == 99


def test_bimodal_field_scenario():
    metrics = temporal_metrics(BIMODAL_FIELD)
    assert metrics["rate_hz_effective"] == pytest.approx(
        58.20020281888859, abs=1e-6
    )
    assert metrics["dt_mean_ms"] == pytest.approx(17.182070707070714, abs=1e-6)
    assert metrics["dt_std_ms"] == pytest.approx(18.84497634220948, abs=1e-6)
    assert metrics["gap_count"] == 25


def test_gap_threshold_constant():
    assert GAP_THRESHOLD_MS == 40.0


@pytest.mark.skipif(
    not EJEMPLO4.exists(), reason="ejemplo4.txt no está en la raíz del repo"
)
def test_ejemplo4_reference_capture():
    payload = json.loads(EJEMPLO4.read_text(encoding="utf-8"))
    metrics = temporal_metrics(payload["timestamps"])

    assert metrics["rate_hz_effective"] == pytest.approx(
        11.10986421277066, abs=1e-6
    )
    assert metrics["dt_mean_ms"] == pytest.approx(90.0101010101016, abs=1e-6)
    assert metrics["dt_std_ms"] == pytest.approx(4.298214215731016, abs=1e-6)
    assert metrics["gap_count"] == 99
