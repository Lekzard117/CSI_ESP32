"""Modular CSI processing pipeline.

Stages are functions of signature ``(data, ...) -> data`` grouped into a
reorderable DSL. 

Input is a time-window matrix shaped``(n_frames, n_subcarriers)`` of complex CSI I/Q samples; the terminal stage
produces a per-timestep motion score.

Amplitude extraction intentionally does **not** use ``CSIKit.get_CSI`` /
``get_metadata``: those crash on single-antenna streams (``TypeError: only
0-dimensional arrays can be converted to Python scalars``). 

Se lee``frame.csi_matrix`` directly and squeeze, matching the ESP32 single-RX layout.

``hampel_filter`` is implemented locally rather than relying on
``CSIKit.util.filters.hampel``, whose rolling window includes the very sample
being tested (``csi[index-k:index+k]``) so an outlier never falls outside its
own median/std and is never removed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, List, Tuple

import numpy as np
from scipy.signal import savgol_filter as _scipy_savgol

from CSIKit.util import filters as _csikit_filters

Array = np.ndarray


# --------------------------------------------------------------------------- #
# Individual stages: every function below maps an array to an array.
# --------------------------------------------------------------------------- #
def get_amplitude(data: "Array") -> Array:
    """Stage 1: convert complex I/Q to real magnitude (single-RX safe)."""
    return np.abs(np.squeeze(data))


def agc_compensation(
    data: Array,
    agc_gains: Array | None = None,
    *,
    baseline_db: float | None = None,
) -> Array:
    """Stage 2: undo receiver gain *changes* relative to a baseline.

    The ESP32 reports the current ``agc_gain`` (dB) for every frame. What
    affects the CSI is the difference with respect to a reference gain, not
    the absolute value: a frame captured 3 dB above the baseline was amplified
    by ``10 ** (3 / 20)`` and must be divided by that factor. Applying the
    absolute gain would attenuate a 50 dB frame by five orders of magnitude.

    Parameters
    ----------
    data:
        Amplitude matrix ``(n_frames, n_subcarriers)``.
    agc_gains:
        Per-frame AGC gain in dB, shape ``(n_frames,)``. Frames with ``NaN``
        are left untouched instead of being guessed.
    baseline_db:
        Reference gain. When omitted, the median of the usable gains in the
        window is used. Pass an explicit value to reuse a baseline measured on
        a calibration capture.

    Notes
    -----
    This is the same relative correction performed by Espressif's
    ``esp_csi_gain_ctrl`` component (record a gain baseline, then compensate).

    The stage is off by default (``PIPELINE_COMPENSATE_AGC=0``). With the
    current firmware, raw amplitude is already independent of the reported
    gain (correlation ~0 on static captures), so enabling this stage adds
    variation instead of removing it. Keep it off unless a capture proves the
    firmware emits uncompensated I/Q.

    This stage deliberately does **not** normalise by frame energy. That would
    also erase real power changes caused by motion; use
    :func:`frame_energy_normalization` explicitly if that is what you want.
    """
    data = np.asarray(data, dtype=np.float64)
    if agc_gains is None:
        return data

    gains = np.asarray(agc_gains, dtype=np.float64).reshape(-1)
    if gains.size != data.shape[0]:
        raise ValueError(
            f"agc_gains must have one value per frame: "
            f"{gains.size} gains for {data.shape[0]} frames"
        )

    usable = np.isfinite(gains)
    if not np.any(usable):
        return data

    baseline = baseline_db
    if baseline is None:
        baseline = float(np.median(gains[usable]))

    rho = np.ones_like(gains)
    rho[usable] = 10.0 ** (-(gains[usable] - baseline) / 20.0)
    return data * rho[:, None]


def frame_energy_normalization(data: Array, enabled: bool = False) -> Array:
    """Stage 2b: optional per-frame energy normalisation (disabled by default).

    Dividing each frame by its own RMS equalises overall power across frames.
    That cancels AGC steps too, but it also erases genuine power changes caused
    by motion, so it is opt-in only (``PIPELINE_ENERGY_NORMALIZATION=1``).
    Keep it off when the goal is motion detection.
    """
    if not enabled:
        return np.asarray(data)
    data = np.asarray(data, dtype=np.float64)
    frame_power = np.sqrt(np.mean(data ** 2, axis=1, keepdims=True)) + 1e-12
    return data / frame_power


def hampel_filter(data: Array, k: int = 3, nsigma: int = 3) -> Array:
    """Stage 3: remove burst/outlier spikes before any smoothing (axis=0).

    For each timestep the median/MAD are computed over the sliding window *not
    including* the point itself, so isolated spikes are reliably replaced.
    """
    data = data.astype(np.float64, copy=False)
    out = data.copy()
    for col in range(data.shape[1]):
        series = data[:, col]
        n = len(series)
        for i in range(n):
            lo = max(0, i - k)
            hi = min(n, i + k + 1)
            win = np.concatenate((series[lo:i], series[i + 1:hi]))
            if win.size == 0:
                continue
            median = np.median(win)
            mad = np.median(np.abs(win - median)) or 1e-12
            if abs(series[i] - median) > nsigma * 1.4826 * mad:
                out[i, col] = median
    return out


def butterworth_filter(data: Array, cutoff: float, fs: float, order: int = 4) -> Array:
    """Stage 4 (option A): Butterworth low-pass smoothing (axis 0)."""
    cols = np.apply_along_axis(
        lambda x: _csikit_filters.lowpass(x, cutoff=cutoff, fs=fs, order=order),
        axis=0, arr=data,
    )
    return cols


def savgol_filter(data: Array, window_length: int = 15, polyorder: int = 3) -> Array:
    """Stage 4 (option B): Savitzky-Golay zero-phase smoothing (axis 0)."""
    return _scipy_savgol(data, window_length=window_length, polyorder=polyorder, axis=0)


# Tras descartar las guardas (6 bajas + 5 altas) el ESP32 deja la subportadora
# central en el índice 26. Llega siempre a cero: es un DC offset del hardware,
# no información del canal, y añade una columna de varianza nula al pipeline.
DC_SUBCARRIER_INDEX = 26

# La posición depende del ancho de la matriz: 64 subportadoras crudas dejan el
# DC en el índice 32; tras las guardas (53 columnas) queda en el 26.
DC_INDEX_BY_WIDTH = {64: 32, 53: DC_SUBCARRIER_INDEX}

# 52 columnas significan que el DC ya se eliminó. Volver a borrar en ese ancho
# quitaría una subportadora útil, así que la etapa debe ser idempotente.
DC_REMOVED_WIDTH = 52


def remove_dc_subcarrier(data: Array, dc_index: int | None = None) -> Array:
    """Stage 5a: drop the hardware DC subcarrier.

    The DC bin is at column 32 for the 64 raw subcarriers and at column 26 once
    the 6/5 guard bands are trimmed (53 columns). A matrix that already has 52
    columns is returned unchanged, so applying the stage twice is safe.
    """
    data = np.asarray(data)
    if data.ndim != 2:
        return data

    width = data.shape[1]
    if width == DC_REMOVED_WIDTH:
        return data

    if dc_index is None:
        dc_index = DC_INDEX_BY_WIDTH.get(width, DC_SUBCARRIER_INDEX)

    if width > dc_index:
        data = np.delete(data, dc_index, axis=1)
    return data


def subcarrier_selection(data: Array, keep: int = 2) -> Array:
    """Stage 5: drop the DC bin, then keep the `keep` most variant subcarriers."""
    data = remove_dc_subcarrier(data)
    variances = np.var(data, axis=0)
    top = np.argsort(variances)[-int(keep):]
    return data[:, top]


def temporal_variance(data: Array, frame_size: int = 5) -> Array:
    """Stage 6: sliding-window variance of amplitude (motion metric)."""
    n = data.shape[0]
    frame_size = int(min(frame_size, n))
    out = np.full(data.shape, np.nan)
    for col in range(data.shape[1]):
        for i in range(n - frame_size + 1):
            out[i, col] = np.var(data[i:i + frame_size, col])
    return out


# --------------------------------------------------------------------------- #
#  Pipeline orchestration: a reorderable list of named stages.
#  Stages may be configured at build time with ``functools.partial`` so the
#  same DSL list can be re-ordered without touching any code.
# --------------------------------------------------------------------------- #
Stage = Tuple[str, Callable[..., Array]]


@dataclass
class Pipeline:
    stages: List[Stage] = field(default_factory=list)

    @property
    def stage_names(self) -> List[str]:
        return [name for name, _ in self.stages]

    def run(self, data: Array) -> Array:
        for _name, fn in self.stages:
            data = fn(data)
        return data