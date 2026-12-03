"""Road-lighting layout helpers and spacing-to-height checks.

Typical practice (indicative, not a standard table):

- Single-sided: poles on one side. Works best when the road is not much
  wider than the mounting height (W/H often up to about 1.0-1.2).
- Opposite (paired): poles on both sides at the same stations. Suited
  to wider carriageways (W/H often around 1.5-2.0 or more).
- Staggered: poles on both sides, offset by about half a spacing.
  A middle ground for medium widths; the closer effective stations
  often help longitudinal uniformity.

Spacing-to-height ratio (S/H)
-----------------------------
With typical full cut-off street-lighting optics, a planning ratio of
about 3 to 4 is common. Wider ratios may still meet *average*
illuminance (lumen method) while failing uniformity or producing dark
patches. This helper flags:

- S/H above 4.0 as "review uniformity"
- S/H above 5.0 as "likely poor uniformity"

These thresholds are rules of thumb from design practice. The actual
limit depends on the luminaire intensity distribution, tilt, overhang
and the uniformity criterion of the chosen lighting class
(EN 13201-2 / CIE 115). Always confirm with a point-by-point
calculation (EN 13201-3 / CIE 140).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .lumen import max_pole_spacing
from .validation import require_one_of, require_positive, require_unit_interval

ARRANGEMENTS = ("single_sided", "staggered", "opposite")

# Indicative practice thresholds, not standard limits.
DEFAULT_REVIEW_S_OVER_H = 4.0
DEFAULT_POOR_S_OVER_H = 5.0
SINGLE_SIDED_REVIEW_W_OVER_H = 1.2
STAGGERED_REVIEW_W_OVER_H = 1.6
OPPOSITE_REVIEW_W_OVER_H = 2.2

LUMINAIRES_PER_SPAN = {
    "single_sided": 1,
    "staggered": 2,
    "opposite": 2,
}


@dataclass(frozen=True)
class LayoutCheck:
    arrangement: str
    spacing_m: float
    mounting_height_m: float
    road_width_m: float
    spacing_to_height: float
    width_to_height: float
    luminaires_per_span: int
    flags: tuple[str, ...]
    ok_for_preliminary_use: bool
    notes: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, object]:
        return {
            "arrangement": self.arrangement,
            "spacing_m": self.spacing_m,
            "mounting_height_m": self.mounting_height_m,
            "road_width_m": self.road_width_m,
            "spacing_to_height": self.spacing_to_height,
            "width_to_height": self.width_to_height,
            "luminaires_per_span": self.luminaires_per_span,
            "flags": list(self.flags),
            "ok_for_preliminary_use": self.ok_for_preliminary_use,
            "notes": list(self.notes),
        }


def luminaires_per_span_for(arrangement: str) -> int:
    key = require_one_of("arrangement", arrangement, ARRANGEMENTS)
    return LUMINAIRES_PER_SPAN[key]


def check_layout(
    spacing_m: float,
    mounting_height_m: float,
    road_width_m: float,
    arrangement: str = "single_sided",
    review_s_over_h: float = DEFAULT_REVIEW_S_OVER_H,
    poor_s_over_h: float = DEFAULT_POOR_S_OVER_H,
) -> LayoutCheck:
    """Check spacing-to-height and width-to-height ratios for an arrangement."""
    spacing = require_positive("spacing_m", spacing_m)
    height = require_positive("mounting_height_m", mounting_height_m)
    width = require_positive("road_width_m", road_width_m)
    arr = require_one_of("arrangement", arrangement, ARRANGEMENTS)
    require_positive("review_s_over_h", review_s_over_h)
    require_positive("poor_s_over_h", poor_s_over_h)
    if poor_s_over_h < review_s_over_h:
        raise ValueError("poor_s_over_h must be >= review_s_over_h.")

    s_h = spacing / height
    w_h = width / height
    flags: list[str] = []
    notes: list[str] = [
        "Thresholds are indicative design practice, not EN 13201 or CIE 115 limits.",
        "Confirm uniformity, glare and edge criteria with a point-by-point calculation.",
    ]

    if s_h > poor_s_over_h:
        flags.append(
            f"S/H = {s_h:.2f} is above {poor_s_over_h:g} and is likely to give poor uniformity."
        )
    elif s_h > review_s_over_h:
        flags.append(
            f"S/H = {s_h:.2f} is above the usual planning ratio of {review_s_over_h:g}; review uniformity."
        )

    if arr == "single_sided" and w_h > SINGLE_SIDED_REVIEW_W_OVER_H:
        flags.append(
            f"W/H = {w_h:.2f} is wide for a single-sided layout; the far side may be under-lit. "
            "Consider staggered or opposite poles, or a taller mounting height."
        )
    elif arr == "staggered" and w_h > STAGGERED_REVIEW_W_OVER_H:
        flags.append(
            f"W/H = {w_h:.2f} is wide even for a staggered layout; consider opposite poles or a taller height."
        )
    elif arr == "opposite" and w_h > OPPOSITE_REVIEW_W_OVER_H:
        flags.append(
            f"W/H = {w_h:.2f} is very wide; check far-lane illuminance and consider a taller height or a mid-reservation row."
        )

    if arr == "single_sided":
        notes.append("Single-sided: n = 1 luminaire per span S in the lumen method.")
    elif arr == "staggered":
        notes.append(
            "Staggered: n = 2 luminaires per span S (one each side, offset by about S/2) "
            "when S is the spacing along one row."
        )
    else:
        notes.append(
            "Opposite: n = 2 luminaires per span S (paired, same stations) "
            "when S is the spacing along one row."
        )

    ok = not any("likely to give poor" in f or "may be under-lit" in f or "very wide" in f for f in flags)
    return LayoutCheck(
        arrangement=arr,
        spacing_m=spacing,
        mounting_height_m=height,
        road_width_m=width,
        spacing_to_height=s_h,
        width_to_height=w_h,
        luminaires_per_span=LUMINAIRES_PER_SPAN[arr],
        flags=tuple(flags),
        ok_for_preliminary_use=ok and s_h <= review_s_over_h,
        notes=tuple(notes),
    )


def recommended_spacing(
    mounting_height_m: float,
    target_s_over_h: float = 3.5,
) -> float:
    """Return a planning spacing from a chosen S/H ratio and mounting height."""
    height = require_positive("mounting_height_m", mounting_height_m)
    ratio = require_positive("target_s_over_h", target_s_over_h)
    return height * ratio


def spacing_capped_by_ratio(
    luminous_flux_lm: float,
    utilization_factor: float,
    maintenance_factor: float,
    target_e_avg_lx: float,
    width_m: float,
    mounting_height_m: float,
    arrangement: str = "single_sided",
    max_s_over_h: float = DEFAULT_REVIEW_S_OVER_H,
) -> dict[str, object]:
    """Combine lumen-method S_max with an S/H uniformity cap.

    Returns the tighter of the two spacings and says which constraint binds.
    """
    arr = require_one_of("arrangement", arrangement, ARRANGEMENTS)
    height = require_positive("mounting_height_m", mounting_height_m)
    max_ratio = require_positive("max_s_over_h", max_s_over_h)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    n = LUMINAIRES_PER_SPAN[arr]
    photo = max_pole_spacing(
        luminous_flux_lm=luminous_flux_lm,
        utilization_factor=uf,
        maintenance_factor=mf,
        target_e_avg_lx=target_e_avg_lx,
        width_m=width_m,
        luminaires_per_span=n,
    )
    cap = height * max_ratio
    if photo.max_spacing_m <= cap:
        chosen = photo.max_spacing_m
        binding = "average_illuminance"
    else:
        chosen = cap
        binding = "spacing_to_height"
    layout = check_layout(chosen, height, width_m, arr)
    from .lumen import average_illuminance

    achieved = average_illuminance(
        luminous_flux_lm=luminous_flux_lm,
        utilization_factor=uf,
        maintenance_factor=mf,
        spacing_m=chosen,
        width_m=width_m,
        luminaires_per_span=n,
    )
    return {
        "arrangement": arr,
        "luminaires_per_span": n,
        "photometric_max_spacing_m": photo.max_spacing_m,
        "uniformity_cap_spacing_m": cap,
        "recommended_spacing_m": chosen,
        "binding_constraint": binding,
        "achieved_average_illuminance_lx": achieved.average_illuminance_lx,
        "layout": layout.as_dict(),
        "note": (
            "Recommended spacing is the lesser of lumen-method S_max and "
            f"H * max_S/H (max_S/H = {max_ratio:g}). "
            "This is still a preliminary figure."
        ),
    }
