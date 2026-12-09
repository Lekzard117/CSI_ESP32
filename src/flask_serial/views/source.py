"""Lectura stateless del vector I/Q parseado publicado por la ventana.

La fuente solo observa: no modifica la adquisición ni aplica transformación
sobre el vector publicado. Una futura fuente de texto serial crudo podrá
implementar el mismo protocolo sin cambiar la capa de presentación.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Protocol, runtime_checkable

import numpy as np

from flask_serial.views.models import FreshnessStatus, IqMatrix, ViewSnapshot

STALE_AFTER_SECONDS = 2.0
DEFAULT_PORT = "/dev/ttyACM0"

logger = logging.getLogger(__name__)


@runtime_checkable
class ViewSource(Protocol):
    """Interfaz de lectura de instantáneas para la vista."""

    def get_snapshot(self, port: str) -> ViewSnapshot:
        """Devuelve siempre un DTO; la ausencia de datos no lanza excepción."""
        ...


class CsiWindowViewSource:
    """Fuente actual: lee la ventana en memoria sin acceso HTTP.

    ``RawSerialViewSource`` será una implementación futura de ``ViewSource``
    para texto serial crudo y no existe todavía en esta misión.
    """

    def __init__(self, state: Any | None = None) -> None:
        self._state = state

    def get_snapshot(self, port: str) -> ViewSnapshot:
        """Observa la instantánea publicada para ``port`` y la clasifica."""
        normalized = str(port).strip() or DEFAULT_PORT
        generated_at = datetime.now(timezone.utc)
        now_epoch = generated_at.timestamp()

        state = self._resolve_state()
        if state is None:
            return _empty_snapshot(normalized, generated_at, ("no_window",))

        try:
            window = state.get_window(normalized)
        except Exception as exc:  # pragma: no cover - defensive boundary
            logger.warning("No se pudo obtener la ventana de %s: %s", normalized, exc)
            return _empty_snapshot(normalized, generated_at, ("no_window",))
        if window is None:
            return _empty_snapshot(normalized, generated_at, ("no_window",))

        try:
            snapshot = window.snapshot()
        except Exception as exc:  # pragma: no cover - defensive boundary
            logger.warning("No se pudo leer la instantánea de %s: %s", normalized, exc)
            return _empty_snapshot(normalized, generated_at, ("empty_snapshot",))
        if snapshot is None:
            return _empty_snapshot(normalized, generated_at, ("empty_snapshot",))

        csi = np.asarray(getattr(snapshot, "subcarriers", None))
        if csi.ndim != 2 or csi.size == 0 or csi.shape[1] == 0:
            return _empty_snapshot(normalized, generated_at, ("empty_snapshot",))

        try:
            timestamps = tuple(float(value) for value in getattr(snapshot, "timestamps", ()))
        except (TypeError, ValueError) as exc:
            logger.warning("Timestamps no utilizables en %s: %s", normalized, exc)
            return _empty_snapshot(normalized, generated_at, ("lag_mismatch",))

        if len(timestamps) != csi.shape[0]:
            logger.warning(
                "Desajuste de dimensión en %s: %s timestamps para %s frames",
                normalized,
                len(timestamps),
                csi.shape[0],
            )
            return _empty_snapshot(normalized, generated_at, ("lag_mismatch",))

        # El timestamp del ESP32 puede ser uptime (p. ej. 447 s), no epoch
        # Unix. Si la ventana expone el instante de recepción en el host,
        # úsalo para medir frescura; si no, cae al timestamp del frame.
        host_last_frame = getattr(snapshot, "last_frame_time", None)
        if isinstance(host_last_frame, (int, float)) and host_last_frame > 0:
            age_seconds = max(0.0, now_epoch - float(host_last_frame))
        else:
            age_seconds = max(0.0, now_epoch - max(timestamps))
        status = _classify_status(snapshot, age_seconds, ready=_is_ready(window, csi.shape[0]))
        warnings = _warnings(
            snapshot, csi, timestamps, status=status, now_epoch=now_epoch
        )
        for code in warnings:
            logger.warning("Aviso de vista en %s: %s", normalized, code)

        real = tuple(tuple(float(value) for value in row) for row in np.real(csi))
        imag = tuple(tuple(float(value) for value in row) for row in np.imag(csi))
        amplitudes = tuple(
            tuple(float(value) for value in row) for row in np.abs(csi)
        )

        return ViewSnapshot(
            port=normalized,
            status=status,
            shape=(int(csi.shape[0]), int(csi.shape[1])),
            timestamps=timestamps,
            iq=IqMatrix(real=real, imag=imag),
            amplitudes=amplitudes,
            generated_at=generated_at,
            age_seconds=age_seconds,
            warnings=warnings,
        )

    def _resolve_state(self) -> Any | None:
        if self._state is not None:
            return self._state
        try:
            from flask_serial import state as state_module

            return state_module.app_state
        except Exception as exc:  # pragma: no cover - defensive boundary
            logger.warning("Estado de la aplicación no disponible: %s", exc)
            return None


def _empty_snapshot(
    port: str, generated_at: datetime, warnings: tuple[str, ...]
) -> ViewSnapshot:
    """Construye un DTO vacío sin inventar datos ni conservar estado previo."""
    return ViewSnapshot(
        port=port,
        status=FreshnessStatus.NO_DATA,
        shape=(0, 0),
        timestamps=(),
        iq=IqMatrix(real=(), imag=()),
        amplitudes=(),
        generated_at=generated_at,
        age_seconds=0.0,
        warnings=warnings,
    )


def _is_ready(window: Any, frame_count: int) -> bool:
    checker = getattr(window, "is_ready", None)
    if callable(checker):
        try:
            return bool(checker())
        except Exception:  # pragma: no cover - defensive boundary
            pass
    configured = getattr(window, "size", frame_count)
    try:
        return frame_count >= int(configured)
    except (TypeError, ValueError):  # pragma: no cover - defensive boundary
        return True


def _classify_status(
    snapshot_like: Any, age_seconds: float, ready: bool | None = None
) -> FreshnessStatus:
    """Clasifica la instantánea recibida, sin consultar memoria previa."""
    if snapshot_like is None:
        return FreshnessStatus.NO_DATA
    if ready is False:
        return FreshnessStatus.WARMING_UP
    if age_seconds > STALE_AFTER_SECONDS:
        return FreshnessStatus.STALE
    return FreshnessStatus.OK


def _warnings(
    snapshot_like: Any,
    csi: np.ndarray,
    timestamps: tuple[float, ...],
    status: FreshnessStatus | None = None,
    now_epoch: float | None = None,
) -> tuple[str, ...]:
    """Genera códigos estables para anomalías locales de la instantánea."""
    codes: list[str] = []
    if snapshot_like is None:
        return ("no_window",)
    if csi.shape[0] == 0 or csi.shape[1] == 0:
        codes.append("empty_snapshot")
    if len(timestamps) != csi.shape[0]:
        codes.append("lag_mismatch")
    if any(later < earlier for earlier, later in zip(timestamps, timestamps[1:])):
        codes.append("non_monotonic_timestamps")
    if timestamps and now_epoch is not None and max(timestamps) > now_epoch:
        codes.append("timestamp_in_future")
    if status is FreshnessStatus.STALE:
        codes.append("stale_snapshot")
    return tuple(codes)
