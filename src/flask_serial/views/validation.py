"""Validación ligera del payload de ``/views/latest``.

Replica intencionalmente ``contracts/view-snapshot.schema.json`` sin añadir
``jsonschema`` como dependencia. Ignora claves extra a propósito.
"""
from __future__ import annotations

import math
from typing import Any

REQUIRED_KEYS = (
    "port",
    "status",
    "shape",
    "timestamps",
    "iq",
    "amplitudes",
    "generated_at",
    "age_seconds",
    "warnings",
)

ALLOWED_STATUSES = frozenset({"no_data", "warming_up", "ok", "stale"})


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _is_shape(value: Any) -> bool:
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(isinstance(item, int) and not isinstance(item, bool) and item >= 0 for item in value)
    )


def validate_payload(payload: Any) -> tuple[bool, str]:
    """Devuelve ``(True, "")`` o ``(False, <código estable>)``."""
    if not isinstance(payload, dict):
        return False, "not_object"
    if any(key not in payload for key in REQUIRED_KEYS):
        return False, "missing_keys"
    if payload["status"] not in ALLOWED_STATUSES:
        return False, "bad_status"
    if not _is_shape(payload["shape"]):
        return False, "bad_shape"

    age = payload["age_seconds"]
    if not _is_number(age) or age < 0:
        return False, "bad_age"

    iq = payload["iq"]
    if not isinstance(iq, dict) or "real" not in iq or "imag" not in iq:
        return False, "bad_iq"
    real, imag = iq["real"], iq["imag"]
    if not isinstance(real, list) or not isinstance(imag, list) or len(real) != len(imag):
        return False, "bad_iq"

    rows, cols = payload["shape"]
    timestamps = payload["timestamps"]
    if not isinstance(timestamps, list) or len(timestamps) != rows:
        return False, "bad_matrix"
    if not all(_is_number(value) for value in timestamps):
        return False, "bad_matrix"

    for matrix in (real, imag, payload["amplitudes"]):
        if not isinstance(matrix, list) or len(matrix) != rows:
            return False, "bad_matrix"
        for row in matrix:
            if not isinstance(row, list) or len(row) != cols:
                return False, "bad_matrix"
            if not all(_is_number(value) for value in row):
                return False, "bad_matrix"

    return True, ""


def normalise_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Copia superficial con ``warnings`` y ``timestamps`` en tipos JSON simples."""
    normalised = dict(payload)
    normalised["warnings"] = [str(item) for item in payload.get("warnings") or []]
    normalised["timestamps"] = [float(item) for item in payload.get("timestamps") or []]
    return normalised
