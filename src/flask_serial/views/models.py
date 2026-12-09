"""Contrato de datos inmutable para la vista en vivo.

La vista observa el vector I/Q parseado tal como se publica y deriva la
amplitud cruda ``|I+jQ|`` de ese mismo vector. No aplica calibración propia.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum

FRESHNESS_VALUES = ("no_data", "warming_up", "ok", "stale")


class FreshnessStatus(str, Enum):
    """Estado de frescura del vector I/Q parseado observado."""

    NO_DATA = "no_data"
    WARMING_UP = "warming_up"
    OK = "ok"
    STALE = "stale"


@dataclass(frozen=True)
class IqMatrix:
    """Componentes real e imaginaria del vector I/Q parseado."""

    real: tuple[tuple[float, ...], ...]
    imag: tuple[tuple[float, ...], ...]

    def to_dict(self) -> dict[str, list[list[float]]]:
        """Devuelve listas planas de floats, listas para JSON."""
        return {
            "real": [list(row) for row in self.real],
            "imag": [list(row) for row in self.imag],
        }


@dataclass(frozen=True)
class ViewSnapshot:
    """Instantánea consultable por la vista.

    Contiene el vector I/Q parseado publicado, su amplitud cruda derivada y
    el estado desactualizado cuando la antigüedad supera el umbral.
    """

    port: str
    status: FreshnessStatus
    shape: tuple[int, int]
    timestamps: tuple[float, ...]
    iq: IqMatrix
    amplitudes: tuple[tuple[float, ...], ...]
    generated_at: datetime
    age_seconds: float
    warnings: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.port, str) or not self.port.strip():
            raise ValueError("port must be a non-empty string")
        if self.age_seconds < 0:
            raise ValueError("age_seconds must be >= 0")
        if len(self.shape) != 2:
            raise ValueError("shape must have exactly two dimensions")

        if self.status is FreshnessStatus.NO_DATA:
            object.__setattr__(self, "shape", (0, 0))
            object.__setattr__(self, "timestamps", ())
            object.__setattr__(self, "iq", IqMatrix((), ()))
            object.__setattr__(self, "amplitudes", ())
            object.__setattr__(self, "age_seconds", 0.0)
            return

        rows, cols = self.shape
        if len(self.timestamps) != rows:
            raise ValueError("timestamps length must match shape[0]")
        matrices = (self.iq.real, self.iq.imag, self.amplitudes)
        if any(len(matrix) != rows for matrix in matrices):
            raise ValueError("all matrices must have shape[0] rows")
        if any(len(row) != cols for matrix in matrices for row in matrix):
            raise ValueError("all matrix rows must have shape[1] columns")

    def to_dict(self) -> dict[str, object]:
        """Serializa exactamente las claves de ``view-snapshot.schema.json``."""
        generated_at = self.generated_at
        if generated_at.tzinfo is None:
            generated_at = generated_at.replace(tzinfo=timezone.utc)
        return {
            "port": self.port,
            "status": self.status.value,
            "shape": [int(value) for value in self.shape],
            "timestamps": [float(value) for value in self.timestamps],
            "iq": self.iq.to_dict(),
            "amplitudes": [list(row) for row in self.amplitudes],
            "generated_at": generated_at.astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z"),
            "age_seconds": float(self.age_seconds),
            "warnings": list(self.warnings),
        }
