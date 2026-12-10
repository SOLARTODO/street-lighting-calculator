"""Metric / imperial unit conversion for the lighting calculators.

The calculation engine is metric (m, m2, lx, km/h). These helpers convert
inputs from imperial units before a calculation and add imperial values to
results afterwards. Flux (lm), factors, ratios and luminance (cd/m2) are the
same in both systems.
"""

from __future__ import annotations

import math

METRIC = "metric"
IMPERIAL = "imperial"
UNIT_SYSTEMS = (METRIC, IMPERIAL)

#: Exact definitions: 1 ft = 0.3048 m; 1 mile = 1609.344 m; 1 fc = 1 lm/ft2.
M_PER_FT = 0.3048
M2_PER_FT2 = M_PER_FT ** 2
LX_PER_FC = 1.0 / M2_PER_FT2          # about 10.7639 lx per footcandle
KMH_PER_MPH = 1.609344

#: quantity -> (metric unit, imperial unit, imperial units per one metric unit)
QUANTITIES: dict[str, tuple[str, str, float]] = {
    "length": ("m", "ft", 1.0 / M_PER_FT),
    "area": ("m2", "ft2", 1.0 / M2_PER_FT2),
    "illuminance": ("lx", "fc", 1.0 / LX_PER_FC),
    "speed": ("km/h", "mph", 1.0 / KMH_PER_MPH),
}

#: Result-key suffix in the metric engine -> (quantity, imperial suffix).
_SUFFIXES = {"_m": ("length", "_ft"), "_m2": ("area", "_ft2"), "_lx": ("illuminance", "_fc")}


def _check(system: str) -> str:
    key = str(system).strip().lower()
    if key not in UNIT_SYSTEMS:
        raise ValueError(f"units must be one of: {', '.join(UNIT_SYSTEMS)}. Got {system!r}.")
    return key


def _finite(value: float) -> float:
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"value must be a finite number, got {value!r}.")
    return v


def unit_label(quantity: str, system: str) -> str:
    """Unit symbol for a quantity in a unit system, e.g. ('length', 'imperial') -> 'ft'."""
    if quantity not in QUANTITIES:
        raise ValueError(f"quantity must be one of: {', '.join(QUANTITIES)}. Got {quantity!r}.")
    metric, imperial, _ = QUANTITIES[quantity]
    return metric if _check(system) == METRIC else imperial


def to_metric(quantity: str, value: float, system: str) -> float:
    """Convert a value entered in ``system`` to the metric engine unit."""
    unit_label(quantity, system)
    v = _finite(value)
    if _check(system) == METRIC:
        return v
    return v / QUANTITIES[quantity][2]


def from_metric(quantity: str, value: float, system: str) -> float:
    """Convert a metric engine value to ``system`` for display."""
    unit_label(quantity, system)
    v = _finite(value)
    if _check(system) == METRIC:
        return v
    return v * QUANTITIES[quantity][2]


def add_imperial(result: object) -> object:
    """Return a copy of a result with imperial siblings for metric keys.

    For every number stored under a key ending in ``_m``, ``_m2`` or ``_lx``
    the copy gains the same key ending in ``_ft``, ``_ft2`` or ``_fc``.
    Metric values are never changed.
    """
    if isinstance(result, dict):
        out: dict = {}
        for k, v in result.items():
            out[k] = add_imperial(v)
            if isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool):
                for suffix, (quantity, imp) in _SUFFIXES.items():
                    if k.endswith(suffix) and math.isfinite(v):
                        out[k[: -len(suffix)] + imp] = from_metric(quantity, v, IMPERIAL)
                        break
        return out
    if isinstance(result, list):
        return [add_imperial(x) for x in result]
    return result
