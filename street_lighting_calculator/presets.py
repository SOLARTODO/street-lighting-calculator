"""Road-type presets that fill typical inputs (v1.4.0).

Each preset is an *indicative starting point* for a preliminary study: a
lighting class, the target average illuminance that class implies, a
typical lit width, mounting height, pole arrangement, S/H cap and common
UF / MF values. Luminaire flux is deliberately not preset: it belongs to
the luminaire the user picks. Presets are not values from a standard and
never replace the project lighting design.
"""

from __future__ import annotations

from .classes import get_lighting_class
from .layout import LUMINAIRES_PER_SPAN, spacing_capped_by_ratio
from .labels import PRELIMINARY_LABEL
from .validation import require_one_of

PRESET_NOTE = (
    "Typical starting values for a preliminary study, not a standard table. "
    "Replace them with the project's own class, geometry and luminaire data."
)

# id: (label, description, application, class_id, width_m, height_m,
#      arrangement, max S/H, UF, MF, site (length_m, width_m, per_mast) or None)
_RAW: dict[str, tuple] = {
    "residential_street": (
        "Residential street", "Low-speed access street with light traffic and footways.",
        "road", "P3", 6.0, 5.0, "single_sided", 4.0, 0.45, 0.80, None),
    "urban_arterial": (
        "Urban arterial", "Multi-lane urban road of high traffic importance.",
        "road", "M3", 14.0, 12.0, "opposite", 3.5, 0.50, 0.80, None),
    "highway": (
        "Highway / expressway", "Dual carriageway, high speed, continuous lighting.",
        "road", "M2", 21.0, 14.0, "opposite", 3.5, 0.50, 0.80, None),
    "car_park": (
        "Car park", "Open surface car park lit by poles over the parking bays.",
        "area", "P2", 20.0, 10.0, "opposite", 3.0, 0.45, 0.75, (60.0, 40.0, 2)),
    "pathway": (
        "Pathway / footway", "Pedestrian and cycle path with low-height poles.",
        "pedestrian", "P4", 3.0, 4.0, "single_sided", 4.0, 0.40, 0.80, None),
}

PRESET_IDS = tuple(_RAW)


def _build(preset_id: str) -> dict[str, object]:
    (label, desc, app, cid, width, height, arr, s_h, uf, mf, site) = _RAW[preset_id]
    crit = get_lighting_class(cid)
    return {
        "preset_id": preset_id,
        "label": label,
        "description": desc,
        "application": app,
        "class_id": cid,
        "class_family": crit.family,
        "target_e_avg_lx": round(crit.approximate_illuminance_lx, 1),
        "width_m": width,
        "mounting_height_m": height,
        "arrangement": arr,
        "luminaires_per_span": LUMINAIRES_PER_SPAN[arr],
        "max_s_over_h": s_h,
        "utilization_factor": uf,
        "maintenance_factor": mf,
        "site_length_m": site[0] if site else None,
        "site_width_m": site[1] if site else None,
        "luminaires_per_mast": site[2] if site else None,
        "note": PRESET_NOTE,
    }


def list_presets() -> list[dict[str, object]]:
    """All road-type presets."""
    return [_build(pid) for pid in PRESET_IDS]


def get_preset(preset_id: str) -> dict[str, object]:
    """One preset by id (case and dash insensitive)."""
    return _build(require_one_of("preset_id", preset_id, PRESET_IDS))


def preset_plan(preset_id: str, luminous_flux_lm: float) -> dict[str, object]:
    """Preset inputs plus the S/H-capped spacing for a chosen luminaire flux."""
    p = get_preset(preset_id)
    plan = spacing_capped_by_ratio(
        luminous_flux_lm=luminous_flux_lm,
        utilization_factor=p["utilization_factor"],
        maintenance_factor=p["maintenance_factor"],
        target_e_avg_lx=p["target_e_avg_lx"],
        width_m=p["width_m"],
        mounting_height_m=p["mounting_height_m"],
        arrangement=p["arrangement"],
        max_s_over_h=p["max_s_over_h"],
    )
    return {"preset": p, "luminous_flux_lm": float(luminous_flux_lm), "spacing": plan,
            "preliminary_note": PRELIMINARY_LABEL}
