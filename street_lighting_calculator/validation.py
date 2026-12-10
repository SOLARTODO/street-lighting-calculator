"""Shared input checks for the lighting calculators."""

from __future__ import annotations

import math


def require_positive(name: str, value: float) -> float:
    if value is None or not math.isfinite(float(value)) or value <= 0:
        raise ValueError(f"{name} must be a positive number, got {value!r}.")
    return float(value)


def require_unit_interval(name: str, value: float, *, allow_one: bool = True) -> float:
    """Require a factor in (0, 1] (or (0, 1) if allow_one is False)."""
    value = float(value)
    upper_ok = value <= 1.0 if allow_one else value < 1.0
    if value <= 0 or not upper_ok:
        bound = "1" if allow_one else "less than 1"
        raise ValueError(f"{name} must be greater than 0 and at most {bound}, got {value!r}.")
    return value


def require_one_of(name: str, value: str, allowed: tuple[str, ...]) -> str:
    key = str(value).strip().lower().replace(" ", "_").replace("-", "_")
    if key not in allowed:
        options = ", ".join(allowed)
        raise ValueError(f"{name} must be one of: {options}. Got {value!r}.")
    return key
