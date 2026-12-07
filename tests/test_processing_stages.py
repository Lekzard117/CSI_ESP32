"""Configuración real del pipeline en ``POST /api/process``.

Verifica que AGC y normalización por energía solo se ejecutan cuando el
entorno/configuración lo pide, y que la columna DC se excluye siempre.
No abre puertos serie ni arranca hilos de adquisición.
"""
from __future__ import annotations

import numpy as np
import pytest

from flask_serial import create_app
from flask_serial import state as state_module
from flask_serial.csi_frame import CsiFrame
from flask_serial.state import AppState

PORT = "/dev/ttyACM0"
N_FRAMES = 20
N_SUBCARRIERS = 30


def _frame(index: int) -> CsiFrame:
    amp = np.ones(N_SUBCARRIERS, dtype=np.float32)
    amp[26] = 0.0  # DC del hardware: siempre cero
    z = (amp + 0j).astype(np.complex64)
    return CsiFrame(
        timestamp=100.0 + index * 0.01,
        source_mac="aa:bb:cc:dd:ee:ff",
        rssi=-50,
        local_timestamp=int((100.0 + index * 0.01) * 1_000_000),
        channel=1,
        noise_floor=-90,
        subcarriers=z,
        amplitudes=amp,
        agc_gain_db=50.0,
        n_valid=N_SUBCARRIERS - 1,
        is_valid=True,
    )


@pytest.fixture
def seeded_state():
    previous = state_module.app_state
    state = AppState(window_size=N_FRAMES, n_subcarriers=N_SUBCARRIERS)
    window = state.store.get_or_create(PORT)
    for index in range(N_FRAMES):
        window.append(_frame(index))
    state_module.app_state = state
    yield state
    state_module.app_state = previous


def _process(config: dict):
    app = create_app({"TESTING": True, **config})
    return app.test_client().post(f"/api/process?port={PORT}")


def test_default_pipeline_skips_agc_energy_and_excludes_dc(seeded_state):
    response = _process({})

    assert response.status_code == 200
    body = response.get_json()
    assert body["stages"] == ["dc", "hampel", "savgol", "variance"]
    assert body["shape"] == [N_FRAMES, N_SUBCARRIERS - 1]


def test_agc_stage_runs_only_when_enabled(seeded_state):
    response = _process({"PIPELINE_COMPENSATE_AGC": True})

    assert response.status_code == 200
    body = response.get_json()
    assert body["stages"] == ["dc", "agc", "hampel", "savgol", "variance"]


def test_energy_normalization_runs_only_when_enabled(seeded_state):
    response = _process({"PIPELINE_ENERGY_NORMALIZATION": True})

    assert response.status_code == 200
    body = response.get_json()
    assert body["stages"] == ["dc", "hampel", "savgol", "energy", "variance"]


def test_both_optional_stages_keep_the_configured_order(seeded_state):
    response = _process(
        {
            "PIPELINE_COMPENSATE_AGC": True,
            "PIPELINE_ENERGY_NORMALIZATION": True,
        }
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["stages"] == [
        "dc", "agc", "hampel", "savgol", "energy", "variance",
    ]
