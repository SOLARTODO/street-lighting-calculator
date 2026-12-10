"""Dimming-profile energy estimate for the luminaires only (v2.1.0).

What it does
------------
Estimates the annual electricity drawn by the *luminaires* of a street or
pathway lighting scheme under a night-time dimming schedule and compares it
with the same luminaires running at full output all night.

* Luminaire full-output system power P (W, including the driver), number of
  poles and luminaires per pole -> N = poles * luminaires per pole.
* Operating hours per night H and nights per year (default 365).
* A dimming schedule: time blocks ``(hours, level %)`` that add up to H, or a
  preset built from H (``full_night``, ``midnight_50``, ``midnight_30``,
  ``motion_sensing``). Presets use example levels; every value is editable.
* Optional motion sensing: in blocks set below the boost level the output rises
  to the boost level for the given share of the block time (occupancy).
* Optional constant control-node / driver standby power per luminaire, counted
  24 h a day in both cases (with and without dimming).
* Optional grid emission factor (kg CO2e per kWh) entered by the user; without
  it no emission figure is produced.

Method (power assumed proportional to the output level)
-------------------------------------------------------
effective level per block  d_eff = d + occ * (boost - d)   when motion sensing is on and d < boost
                           d_eff = d                       otherwise
equivalent full-output hours per night  EFH = sum(h_i * d_eff_i / 100)
annual luminaire energy, dimmed      E_dim  = N * P * EFH * nights / 1000           (kWh)
annual luminaire energy, no dimming  E_full = N * P * H   * nights / 1000           (kWh)
standby energy (both cases)          E_sb   = N * P_sb * 24 * nights / 1000         (kWh)
saving                               E_full + E_sb - (E_dim + E_sb), as % of E_full + E_sb

Lighting only: no PV generation, battery or autonomy sizing, no prices or
running-cost figures.

Preliminary selection reference only; construction must follow
project-issued construction drawings.
"""

from __future__ import annotations

import math

from .labels import PRELIMINARY_LABEL
from .products import PRODUCT_CATEGORIES, engineering_guides
from .validation import require_positive

DIMMING_PRESETS = ("full_night", "midnight_50", "midnight_30", "motion_sensing")

PRESET_LABELS = {
    "full_night": "Full output all night (no dimming)",
    "midnight_50": "100 % until midnight, then 50 %",
    "midnight_30": "100 % until midnight, then 30 %",
    "motion_sensing": "100 % until midnight, then 20 % base with motion boost to 100 % (20 % occupancy)",
}

#: Example motion-sensing values used by the ``motion_sensing`` preset (user-editable).
PRESET_MOTION = {"motion_sensing": (100.0, 20.0)}

DEFAULT_NIGHTS_PER_YEAR = 365.0
_EPS = 1e-6

#: SOLARTODO pages shown with the result (lighting pages only).
DIMMING_CATEGORY_IDS = ("smart-streetlight", "led-street-light-head")
DIMMING_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights with remote dimming schedules and sensors on the pole.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways.",
}

METHOD_NOTE = (
    "Power is assumed proportional to the output level. Real drivers draw a little "
    "more than this at deep dimming levels; use the driver's measured power-versus-level "
    "data when you have it."
)


def _require_level(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v) or v < 0 or v > 100:
        raise ValueError(f"{name} must be between 0 and 100 %, got {value!r}.")
    return v


def _require_non_negative(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError(f"{name} must be zero or a positive number, got {value!r}.")
    return v


def dimming_preset(preset: str, night_hours: float, hours_before_midnight: float | None = None) -> dict:
    """Schedule blocks for a preset, built from the operating hours per night.

    ``hours_before_midnight`` is the time from switch-on to midnight
    (default: half of the night, i.e. a night centred on midnight).
    """
    key = str(preset).strip().lower().replace("-", "_").replace(" ", "_")
    if key not in DIMMING_PRESETS:
        raise ValueError(f"preset must be one of: {', '.join(DIMMING_PRESETS)}. Got {preset!r}.")
    h = require_positive("night_hours", night_hours)
    if h > 24:
        raise ValueError(f"night_hours must be at most 24, got {night_hours!r}.")
    hb = h / 2.0 if hours_before_midnight is None else _require_non_negative(
        "hours_before_midnight", hours_before_midnight)
    if hb > h + _EPS:
        raise ValueError("hours_before_midnight must not exceed night_hours.")
    hb = min(hb, h)
    after = h - hb
    if key == "full_night":
        blocks = [(h, 100.0)]
    else:
        low = {"midnight_50": 50.0, "midnight_30": 30.0, "motion_sensing": 20.0}[key]
        blocks = [(hb, 100.0), (after, low)]
    blocks = [{"hours": b[0], "level_pct": b[1]} for b in blocks if b[0] > _EPS]
    boost, occ = PRESET_MOTION.get(key, (None, None))
    return {
        "preset": key,
        "label": PRESET_LABELS[key],
        "night_hours": h,
        "hours_before_midnight": hb,
        "blocks": blocks,
        "motion_boost_pct": boost,
        "motion_occupancy_pct": occ,
        "note": "Example levels, user-editable; not a recommendation for a specific road.",
    }


def _normalise_blocks(blocks) -> list[dict]:
    out = []
    if not blocks:
        raise ValueError("Give at least one schedule block (hours, level %) or a preset.")
    for i, b in enumerate(blocks):
        if isinstance(b, dict):
            hours, level = b.get("hours"), b.get("level_pct")
        else:
            hours, level = b[0], b[1]
        out.append({
            "hours": require_positive(f"blocks[{i}].hours", hours),
            "level_pct": _require_level(f"blocks[{i}].level_pct", level),
        })
    return out


def dimming_energy(
    luminaire_power_w: float,
    poles: int,
    luminaires_per_pole: int = 1,
    blocks=None,
    preset: str | None = None,
    night_hours: float | None = None,
    hours_before_midnight: float | None = None,
    nights_per_year: float = DEFAULT_NIGHTS_PER_YEAR,
    standby_power_w: float = 0.0,
    motion_boost_pct: float | None = None,
    motion_occupancy_pct: float | None = None,
    emission_factor_kg_per_kwh: float | None = None,
) -> dict:
    """Annual luminaire energy under a dimming schedule versus no dimming."""
    p = require_positive("luminaire_power_w", luminaire_power_w)
    n_poles = require_positive("poles", poles)
    per_pole = require_positive("luminaires_per_pole", luminaires_per_pole)
    if n_poles != int(n_poles) or per_pole != int(per_pole):
        raise ValueError("poles and luminaires_per_pole must be whole numbers.")
    n_lum = int(n_poles) * int(per_pole)
    nights = require_positive("nights_per_year", nights_per_year)
    if nights > 366:
        raise ValueError(f"nights_per_year must be at most 366, got {nights_per_year!r}.")
    standby = _require_non_negative("standby_power_w", standby_power_w)

    preset_info = None
    if preset is not None and str(preset).strip():
        if blocks:
            raise ValueError("Give either a preset or schedule blocks, not both.")
        if night_hours is None:
            raise ValueError("A preset needs the operating hours per night (night_hours).")
        preset_info = dimming_preset(preset, night_hours, hours_before_midnight)
        sched = preset_info["blocks"]
        if motion_boost_pct is None and motion_occupancy_pct is None:
            motion_boost_pct = preset_info["motion_boost_pct"]
            motion_occupancy_pct = preset_info["motion_occupancy_pct"]
    else:
        sched = _normalise_blocks(blocks)
    h_total = sum(b["hours"] for b in sched)
    if h_total > 24 + _EPS:
        raise ValueError(f"Schedule blocks add up to {h_total:g} h; a night cannot exceed 24 h.")
    if preset_info is None and night_hours is not None:
        nh = require_positive("night_hours", night_hours)
        if abs(nh - h_total) > _EPS:
            raise ValueError(
                f"Schedule blocks add up to {h_total:g} h but night_hours is {nh:g} h; make them equal."
            )

    motion = None
    if motion_boost_pct is not None or motion_occupancy_pct is not None:
        if motion_boost_pct is None or motion_occupancy_pct is None:
            raise ValueError("Motion sensing needs both motion_boost_pct and motion_occupancy_pct.")
        boost = _require_level("motion_boost_pct", motion_boost_pct)
        occ = _require_level("motion_occupancy_pct", motion_occupancy_pct)
        motion = {"boost_pct": boost, "occupancy_pct": occ}

    rows = []
    efh = 0.0
    for b in sched:
        d = b["level_pct"]
        d_eff = d
        if motion is not None and d < motion["boost_pct"]:
            d_eff = d + motion["occupancy_pct"] / 100.0 * (motion["boost_pct"] - d)
        e_h = b["hours"] * d_eff / 100.0
        efh += e_h
        rows.append({
            "hours": b["hours"],
            "level_pct": d,
            "effective_level_pct": d_eff,
            "energy_per_luminaire_wh_per_night": p * e_h,
        })

    e_dim = n_lum * p * efh * nights / 1000.0
    e_full = n_lum * p * h_total * nights / 1000.0
    e_sb = n_lum * standby * 24.0 * nights / 1000.0
    total_dim = e_dim + e_sb
    total_full = e_full + e_sb
    saving = total_full - total_dim
    saving_pct = 100.0 * saving / total_full if total_full > 0 else 0.0

    emissions = None
    if emission_factor_kg_per_kwh is not None:
        ef = _require_non_negative("emission_factor_kg_per_kwh", emission_factor_kg_per_kwh)
        emissions = {
            "emission_factor_kg_per_kwh": ef,
            "factor_source": "entered by the user",
            "annual_kg_with_dimming": total_dim * ef,
            "annual_kg_without_dimming": total_full * ef,
            "annual_kg_avoided": saving * ef,
        }

    notes = [METHOD_NOTE]
    if any(r["level_pct"] < 100 for r in rows):
        notes.append(
            "Check that the lighting class still holds at the lowest programmed level "
            "(see the SOLARTODO note on field photometry for adaptively dimmed roadways)."
        )
    if standby > 0:
        notes.append("Standby power is counted 24 h a day in both cases, so it lowers the percentage saving.")
    notes.append("Luminaire energy only: no PV generation, battery or autonomy sizing, no prices or running costs.")

    return {
        "mode": "dimming_energy",
        "luminaire_power_w": p,
        "poles": int(n_poles),
        "luminaires_per_pole": int(per_pole),
        "luminaire_count": n_lum,
        "connected_load_kw": n_lum * p / 1000.0,
        "night_hours": h_total,
        "nights_per_year": nights,
        "annual_operating_hours": h_total * nights,
        "preset": preset_info,
        "blocks": rows,
        "motion_sensing": motion,
        "standby_power_w": standby,
        "equivalent_full_output_hours_per_night": efh,
        "average_output_level_pct": 100.0 * efh / h_total,
        "annual_energy_per_luminaire_kwh": total_dim / n_lum,
        "annual_energy_with_dimming_kwh": total_dim,
        "annual_energy_without_dimming_kwh": total_full,
        "annual_standby_energy_kwh": e_sb,
        "annual_saving_kwh": saving,
        "saving_pct": saving_pct,
        "emissions": emissions,
        "matching_product_categories": [
            {"category_id": cid, "label": PRODUCT_CATEGORIES[cid]["label"], "url": PRODUCT_CATEGORIES[cid]["url"],
             "reason": DIMMING_CATEGORY_REASONS[cid]}
            for cid in DIMMING_CATEGORY_IDS
        ],
        "engineering_guides": engineering_guides("road"),
        "formulas": {
            "effective_level": "d_eff = d + occ * (boost - d) when motion sensing is on and d < boost, else d",
            "equivalent_full_output_hours": "EFH = sum(h_i * d_eff_i / 100)",
            "energy_with_dimming": "E_dim = N * P * EFH * nights / 1000 + N * P_standby * 24 * nights / 1000",
            "energy_without_dimming": "E_full = N * P * H * nights / 1000 + N * P_standby * 24 * nights / 1000",
            "saving_pct": "100 * (E_full - E_dim) / E_full",
        },
        "notes": notes,
        "preliminary_note": PRELIMINARY_LABEL,
    }
