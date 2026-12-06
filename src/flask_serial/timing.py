"""Métricas temporales de una secuencia de timestamps CSI.

Funciones puras, sin estado y sin dependencias externas: reciben los
timestamps del dispositivo (pueden ser uptime, no epoch) y devuelven los
cuatro indicadores que expone la API.

Solo se usan diferencias entre timestamps, nunca el reloj del host, para
que el cálculo funcione aunque el ESP32 no tenga hora real.
"""
from __future__ import annotations

from statistics import fmean, pstdev
from typing import Iterable, List

# Un intervalo estrictamente mayor que este valor se considera un hueco.
GAP_THRESHOLD_MS = 40.0


def temporal_metrics(timestamps: Iterable[float]) -> dict:
    """Calcula las métricas temporales de una ventana de frames.

    Parameters
    ----------
    timestamps:
        Timestamps en segundos, en el orden en que llegaron los frames.

    Returns
    -------
    dict
        ``rate_hz_effective``: ``(n - 1) / (t_ultimo - t_primero)``.
        ``dt_mean_ms``: media aritmética de los intervalos en milisegundos.
        ``dt_std_ms``: desviación estándar poblacional de esos intervalos.
        ``gap_count``: número de intervalos con ``dt > 40.0`` ms.

    Notes
    -----
    Con menos de dos frames no existen intervalos: se devuelven ceros.
    Si el span no es positivo (timestamps idénticos o desordenados) la tasa
    también es ``0.0``; nunca se lanza ``ZeroDivisionError``.
    """
    values: List[float] = [float(t) for t in timestamps]
    n = len(values)

    if n < 2:
        return {
            "rate_hz_effective": 0.0,
            "dt_mean_ms": 0.0,
            "dt_std_ms": 0.0,
            "gap_count": 0,
        }

    dts_ms = [
        (current - previous) * 1000.0
        for previous, current in zip(values, values[1:])
    ]
    span = values[-1] - values[0]
    # n frames delimitan n - 1 intervalos; dividir por n sobreestimaría.
    rate_hz_effective = (n - 1) / span if span > 0.0 else 0.0

    return {
        "rate_hz_effective": rate_hz_effective,
        "dt_mean_ms": fmean(dts_ms),
        "dt_std_ms": pstdev(dts_ms),
        "gap_count": sum(1 for dt in dts_ms if dt > GAP_THRESHOLD_MS),
    }
