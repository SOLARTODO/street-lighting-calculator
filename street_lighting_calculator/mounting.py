"""Indicative mounting-height suggestions versus road width.

These figures come from common outdoor-lighting practice, not from a
binding table in EN 13201 or CIE 115. Standards specify photometric
outcomes (luminance, illuminance, uniformity, glare), not a unique
mounting height. Height should be chosen together with the luminaire
optics, overhang, tilt, arrangement and any restrictions on columns.

Indicative starting bands
-------------------------
- Residential access / footway-adjacent: about 6 m to 8 m
- Urban collector: about 8 m to 10 m
- Urban arterial / major road: about 10 m to 12 m
- High-speed road: about 12 m to 15 m
- High-mast yards, interchanges and large areas: about 18 m to 45 m

Arrangement versus width (rules of thumb)
-----------------------------------------
- Single-sided is usually comfortable when W/H is not much above 1.0
  (review above about 1.2).
- Staggered suits medium widths (W/H around 1.0 to 1.5).
- Opposite suits wider carriageways (W/H around 1.5 to 2.0+).

A simple starting height used here:

- single-sided: H close to the road width, clamped to 6-14 m
- staggered: H close to 0.75 * width, clamped to 6-14 m
- opposite: H close to 0.55 * width, clamped to 8-15 m
- high-mast: H close to 0.25 * the shorter site dimension, clamped
  to 18-45 m (optional path when arrangement is 'high_mast')
"""

from __future__ import annotations

from dataclasses import dataclass

from .layout import ARRANGEMENTS, check_layout
from .validation import require_one_of, require_positive

HEIGHT_ARRANGEMENTS = ARRANGEMENTS + ("high_mast",)


@dataclass(frozen=True)
class MountingSuggestion:
    road_width_m: float
    arrangement: str
    suggested_height_m: float
    typical_band_m: tuple[float, float]
    suggested_spacing_m: float
    spacing_to_height_used: float
    width_to_height: float
    arrangement_comment: str
    notes: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "road_width_m": self.road_width_m,
            "arrangement": self.arrangement,
            "suggested_height_m": self.suggested_height_m,
            "typical_band_m": list(self.typical_band_m),
            "suggested_spacing_m": self.suggested_spacing_m,
            "spacing_to_height_used": self.spacing_to_height_used,
            "width_to_height": self.width_to_height,
            "arrangement_comment": self.arrangement_comment,
            "notes": list(self.notes),
        }


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def suggest_arrangement(road_width_m: float, mounting_height_m: float) -> str:
    """Pick a preliminary arrangement from the W/H ratio."""
    width = require_positive("road_width_m", road_width_m)
    height = require_positive("mounting_height_m", mounting_height_m)
    ratio = width / height
    if ratio <= 1.15:
        return "single_sided"
    if ratio <= 1.6:
        return "staggered"
    return "opposite"


def suggest_mounting_height(
    road_width_m: float,
    arrangement: str = "single_sided",
    target_s_over_h: float = 3.5,
) -> MountingSuggestion:
    """Suggest a mounting height, and a planning spacing, for a road width."""
    width = require_positive("road_width_m", road_width_m)
    arr = require_one_of("arrangement", arrangement, HEIGHT_ARRANGEMENTS)
    ratio = require_positive("target_s_over_h", target_s_over_h)

    notes = [
        "Indicative practice only — not an EN 13201 or CIE 115 requirement.",
        "Choose height together with luminaire optics, overhang, tilt and site constraints.",
    ]

    if arr == "single_sided":
        raw = width * 1.0
        height = _clamp(raw, 6.0, 14.0)
        band = (6.0, 14.0)
        comment = (
            "Single-sided columns on one verge or footway. "
            "Best when the road is not much wider than the mounting height."
        )
    elif arr == "staggered":
        raw = width * 0.75
        height = _clamp(raw, 6.0, 14.0)
        band = (6.0, 14.0)
        comment = (
            "Staggered columns on both sides, offset by about half a spacing. "
            "A usual choice for medium-width urban roads."
        )
    elif arr == "opposite":
        raw = width * 0.55
        height = _clamp(raw, 8.0, 15.0)
        band = (8.0, 15.0)
        comment = (
            "Opposite (paired) columns on both sides at the same stations. "
            "Suited to wider carriageways and multi-lane roads."
        )
    else:
        raw = width * 0.25
        height = _clamp(raw, 18.0, 45.0)
        band = (18.0, 45.0)
        comment = (
            "High-mast starting height for a large paved width or site dimension. "
            "Aiming, headframe capacity and lowering gear must be designed separately."
        )
        notes.append(
            "For yards and interchanges, also run the high-mast area calculator "
            "on the full site rectangle, not only on a road width."
        )

    height = round(height, 1)
    spacing = round(height * ratio, 1)
    w_h = width / height

    if arr != "high_mast":
        layout = check_layout(spacing, height, width, arr)
        if layout.flags:
            notes.extend(layout.flags)

    if arr == "single_sided" and w_h > 1.2:
        comment += " This width is on the high side for single-sided lighting; consider staggered or opposite."
    if arr == "staggered" and w_h <= 1.0:
        comment += " At this W/H, single-sided lighting may already be sufficient."

    return MountingSuggestion(
        road_width_m=width,
        arrangement=arr,
        suggested_height_m=height,
        typical_band_m=band,
        suggested_spacing_m=spacing,
        spacing_to_height_used=ratio,
        width_to_height=w_h,
        arrangement_comment=comment,
        notes=tuple(notes),
    )
