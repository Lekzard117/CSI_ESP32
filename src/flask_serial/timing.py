"""Métricas temporales de una secuencia de timestamps CSI.

Funciones puras, sin estado y sin dependencias externas: reciben los
timestamps del dispositivo (pueden ser uptime, no epoch) y devuelven los
cuatro indicadores que expone la API.

Solo se usan diferencias entre timestamps, nunca el reloj del host, para
que el cálculo funcione aunque el ESP32 no tenga hora real.
"""
from __future__ import annotations

from statistics import fmean, median, pstdev
from typing import Iterable, List, Tuple

# Un intervalo estrictamente mayor que este valor se considera un hueco.
GAP_THRESHOLD_MS = 40.0

# Cuando el reloj del ESP32 se reinicia, el timestamp cae de golpe a un valor
# pequeño. Solo tratamos como "wrap" un retroceso grande; el jitter normal
# (frames que llegan ligeramente fuera de orden) no se toca.
WRAP_REGRESSION_THRESHOLD_S = 1.0

# Paso de emergencia cuando aún no hay suficientes intervalos recientes para
# estimar la cadencia real del dispositivo.
WRAP_STEP_S = 0.1

# El instante exacto del wrap es desconocido. En lugar de inventar un salto
# fijo, usamos la mediana de los últimos intervalos normales; con al menos
# estos tres intervalos la estimación ya es estable.
WRAP_RECENT_DT_COUNT = 10
WRAP_RECENT_DT_MIN = 3


def _unwrap_with_count(
    values: List[float],
    *,
    step_s: float,
    regression_threshold_s: float,
) -> Tuple[List[float], int]:
    """Devuelve la secuencia desenvuelta y cuántos wraps se corrigieron."""
    if not values:
        return [], 0

    unwrapped = [values[0]]
    offset = 0.0
    recent_dts: List[float] = []
    wrap_count = 0

    for raw in values[1:]:
        current = raw + offset
        previous = unwrapped[-1]
        if current < previous - regression_threshold_s:
            step = step_s
            positive = [dt for dt in recent_dts if dt > 0.0]
            if len(positive) >= WRAP_RECENT_DT_MIN:
                step = median(positive)
            current = previous + step
            offset = current - raw
            wrap_count += 1
        else:
            delta = current - previous
            if delta > 0.0:
                recent_dts.append(delta)
                if len(recent_dts) > WRAP_RECENT_DT_COUNT:
                    del recent_dts[:-WRAP_RECENT_DT_COUNT]
        unwrapped.append(current)

    return unwrapped, wrap_count


def unwrap_timestamps(
    timestamps: Iterable[float],
    *,
    step_s: float = WRAP_STEP_S,
    regression_threshold_s: float = WRAP_REGRESSION_THRESHOLD_S,
) -> List[float]:
    """Desenvuelve reinicios del reloj del dispositivo.

    Si un timestamp retrocede más de ``regression_threshold_s`` respecto al
    último valor aceptado, se asume un wrap del contador y se le suma el
    offset necesario para que quede un intervalo después del anterior. El
    intervalo se estima con la mediana de los últimos ``WRAP_RECENT_DT_COUNT``
    intervalos normales; si aún no hay al menos ``WRAP_RECENT_DT_MIN``, se usa
    ``step_s`` como respaldo. Es una heurística: el instante exacto del
    reinicio es desconocido, por eso solo se usa para métricas temporales y
    para publicar la ventana con timestamps continuos; los frames crudos no
    se modifican.
    """
    values = [float(t) for t in timestamps]
    unwrapped, _ = _unwrap_with_count(
        values,
        step_s=step_s,
        regression_threshold_s=regression_threshold_s,
    )
    return unwrapped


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
        ``wrap_count``: cantidad de reinicios de reloj detectados.

    Notes
    -----
    Con menos de dos frames no existen intervalos: se devuelven ceros.
    Si el span no es positivo (timestamps idénticos o desordenados) la tasa
    también es ``0.0``; nunca se lanza ``ZeroDivisionError``.

    Los timestamps pasan por :func:`unwrap_timestamps` antes de calcular los
    intervalos. Así un reinicio del contador del ESP32 no hunde la tasa a cero
    ni genera un ``dt`` negativo gigante. El desorden pequeño no se corrige.
    """
    values, wrap_count = _unwrap_with_count(
        [float(t) for t in timestamps],
        step_s=WRAP_STEP_S,
        regression_threshold_s=WRAP_REGRESSION_THRESHOLD_S,
    )
    n = len(values)

    if n < 2:
        return {
            "rate_hz_effective": 0.0,
            "dt_mean_ms": 0.0,
            "dt_std_ms": 0.0,
            "gap_count": 0,
            "wrap_count": wrap_count,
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
        "wrap_count": wrap_count,
    }
