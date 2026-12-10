"""Courtyard and pathway spacing mode for low-height pedestrian (P-class) luminaires (v1.6.0).

Inputs
------
* P lighting class P1-P6 (target maintained average illuminance from the existing
  indicative P-class table) **or** a user target E_avg. If both are given, the user
  target is used and the class values are listed beside it.
* Lit width W of the path / courtyard strip, pole mounting height H (low-height
  pedestrian luminaires, typically <= 6 m), luminaire flux Phi, UF, MF.
* Layout along the path: ``single_sided``, ``opposite`` (both sides, paired) or
  ``staggered`` (both sides, offset by S/2). S is the spacing along *one* row, as in
  the rest of the tool: n = 1 (single-sided) or n = 2 (opposite / staggered).
* Optional path length L to count poles, and a user-editable maximum S/H
  (default 4.0, "planning practice, user-editable", not a standard limit).

Outputs
-------
* Photometric maximum spacing by the lumen method
  ``S_max = Phi * n * UF * MF / (E_target * W)``.
* S/H at S_max and the S/H planning cap H * max S/H.
* Recommended spacing = min(S_max, H * max S/H) and which constraint binds.
* S/H at the recommended spacing and the achieved average illuminance there.
* Number of poles for path length L at the recommended spacing for the chosen layout.
* Matching SOLARTODO courtyard / garden category pages, pedestrian engineering guides
  and example product pages (solartodo.com and mall.solartodo.com only).

Pole count (poles from x = 0 to x = L along the path, both ends included when they
fall on a station)
----------------------------------------------------------------------------------
* single_sided: one row, stations 0, S, 2S, ...  ->  floor(L / S) + 1
* opposite:     two rows at the same stations   ->  2 * (floor(L / S) + 1)
* staggered:    row A at 0, S, 2S, ... ; row B offset by S/2 at S/2, 3S/2, ...
                row A: floor(L / S) + 1
                row B: floor(L / S - 1/2) + 1 if L >= S/2, else 0
                total = row A + row B
No extra pole is added at x = L when L is not a multiple of S; the uncovered end
piece L - floor(L / S) * S is reported.

Lighting only: no PV generation or energy-storage sizing, no prices.

Preliminary selection reference only; construction must follow
project-issued construction drawings.
"""

from __future__ import annotations

import math

from .classes import get_lighting_class
from .layout import ARRANGEMENTS, DEFAULT_REVIEW_S_OVER_H, LUMINAIRES_PER_SPAN
from .lumen import average_illuminance, max_pole_spacing
from .labels import PRELIMINARY_LABEL
from .products import PRODUCT_CATEGORIES, engineering_guides, example_products
from .validation import require_positive, require_unit_interval

P_CLASSES = ("P1", "P2", "P3", "P4", "P5", "P6")

LAYOUT_ALIASES = {
    "single_sided": "single_sided",
    "single_side": "single_sided",
    "single": "single_sided",
    "opposite": "opposite",
    "both_sides_opposite": "opposite",
    "staggered": "staggered",
    "both_sides_staggered": "staggered",
}

#: Low-height pedestrian luminaires are typically mounted at or below this height.
TYPICAL_MAX_HEIGHT_M = 6.0
_EPS = 1e-9

MAX_S_OVER_H_LABEL = "planning practice, user-editable (not a standard limit)"

POLE_COUNT_RULES = {
    "single_sided": "floor(L / S) + 1 (one row, stations 0, S, 2S, ... up to L)",
    "opposite": "2 * (floor(L / S) + 1) (two rows at the same stations)",
    "staggered": (
        "row A floor(L / S) + 1 (stations 0, S, 2S, ...) + row B floor(L / S - 1/2) + 1 "
        "(stations S/2, 3S/2, ...; 0 when L < S/2)"
    ),
}

#: SOLARTODO category pages already used by the tool for low pedestrian lighting.
COURTYARD_CATEGORY_IDS = ("courtyard-light", "solar-streetlight")
COURTYARD_CATEGORY_REASONS = {
    "courtyard-light": "Courtyard, pathway and garden luminaires on short poles for P-class pedestrian areas.",
    "solar-streetlight": "Includes courtyard, pathway and garden luminaires on short poles.",
}


def normalise_layout(layout: str) -> str:
    key = str(layout).strip().lower().replace(" ", "_").replace("-", "_")
    if key not in LAYOUT_ALIASES:
        raise ValueError(
            "layout must be one of: single_sided, opposite, staggered "
            f"(aliases: single_side, both_sides_opposite, both_sides_staggered). Got {layout!r}."
        )
    return LAYOUT_ALIASES[key]


def _stations(length_m: float, spacing_m: float, start_m: float) -> int:
    if length_m + _EPS < start_m:
        return 0
    return int(math.floor((length_m - start_m) / spacing_m + _EPS)) + 1


def pole_count(path_length_m: float, spacing_m: float, layout: str = "single_sided") -> dict:
    """Number of poles along a path of length L at spacing S for one layout."""
    length = require_positive("path_length_m", path_length_m)
    spacing = require_positive("spacing_m", spacing_m)
    arr = normalise_layout(layout)
    side_a = _stations(length, spacing, 0.0)
    if arr == "single_sided":
        side_b = 0
    elif arr == "opposite":
        side_b = side_a
    else:
        side_b = _stations(length, spacing, spacing / 2.0)
    end_piece = length - (side_a - 1) * spacing
    if end_piece < _EPS:
        end_piece = 0.0
    return {
        "layout": arr,
        "path_length_m": length,
        "spacing_m": spacing,
        "poles_side_a": side_a,
        "poles_side_b": side_b,
        "pole_count": side_a + side_b,
        "end_piece_m": end_piece,
        "rule": POLE_COUNT_RULES[arr],
    }


def _target(p_class: str | None, target_e_avg_lx: float | None) -> tuple[float, dict]:
    cls = None
    if p_class is not None and str(p_class).strip():
        key = str(p_class).strip().upper()
        if key not in P_CLASSES:
            raise ValueError(
                f"p_class must be a pedestrian class P1-P6, got {p_class!r}."
            )
        c = get_lighting_class(key)
        cls = {
            "class_id": c.class_id,
            "description": c.description,
            "average_illuminance_lx": c.average_illuminance_lx,
            "minimum_illuminance_lx": c.minimum_illuminance_lx,
            "source_note": c.source_note,
        }
    if target_e_avg_lx is not None:
        target = require_positive("target_e_avg_lx", target_e_avg_lx)
        source = "user target E_avg"
        if cls is not None:
            source += f" (entered by the user; the {cls['class_id']} class value is listed beside it)"
    elif cls is not None:
        target = float(cls["average_illuminance_lx"])
        source = f"{cls['class_id']} maintained average illuminance (indicative P-class table)"
    else:
        raise ValueError("Give a P lighting class (P1-P6) or a user target E_avg.")
    return target, {
        "target_e_avg_lx": target,
        "target_source": source,
        "p_class": cls,
        "target_minimum_illuminance_lx": cls["minimum_illuminance_lx"] if cls else None,
    }


def _matching_products() -> list[dict]:
    out = []
    for cid in COURTYARD_CATEGORY_IDS:
        c = PRODUCT_CATEGORIES[cid]
        out.append({"category_id": cid, "label": c["label"], "url": c["url"],
                    "reason": COURTYARD_CATEGORY_REASONS[cid]})
    return out


def courtyard_pathway_spacing(
    luminous_flux_lm: float,
    utilization_factor: float,
    maintenance_factor: float,
    lit_width_m: float,
    mounting_height_m: float,
    p_class: str | None = None,
    target_e_avg_lx: float | None = None,
    layout: str = "single_sided",
    path_length_m: float | None = None,
    max_s_over_h: float = DEFAULT_REVIEW_S_OVER_H,
) -> dict:
    """Courtyard / pathway spacing for low-height P-class luminaires."""
    phi = require_positive("luminous_flux_lm", luminous_flux_lm)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    width = require_positive("lit_width_m", lit_width_m)
    height = require_positive("mounting_height_m", mounting_height_m)
    ratio = require_positive("max_s_over_h", max_s_over_h)
    arr = normalise_layout(layout)
    n = LUMINAIRES_PER_SPAN[arr]
    target, tinfo = _target(p_class, target_e_avg_lx)

    photo = max_pole_spacing(phi, uf, mf, target, width, n)
    s_max = photo.max_spacing_m
    cap = height * ratio
    if s_max <= cap:
        s_rec, binding = s_max, "average_illuminance"
    else:
        s_rec, binding = cap, "spacing_to_height"
    achieved = average_illuminance(phi, uf, mf, s_rec, width, n).average_illuminance_lx

    notes = [
        "The lumen method gives average illuminance only; P-class minimum illuminance "
        "(Emin) and uniformity need a point-by-point calculation with luminaire photometry.",
        f"The maximum S/H of {ratio:g} is {MAX_S_OVER_H_LABEL}.",
    ]
    if height > TYPICAL_MAX_HEIGHT_M:
        notes.append(
            f"Mounting height {height:g} m is above {TYPICAL_MAX_HEIGHT_M:g} m; this mode is meant "
            "for low-height pedestrian luminaires (typically <= 6 m)."
        )

    poles = None
    if path_length_m is not None:
        poles = pole_count(path_length_m, s_rec, arr)

    return {
        "mode": "courtyard_pathway",
        "layout": arr,
        "luminaires_per_span": n,
        "luminous_flux_lm": phi,
        "utilization_factor": uf,
        "maintenance_factor": mf,
        "lit_width_m": width,
        "mounting_height_m": height,
        "target_e_avg_lx": target,
        "target_source": tinfo["target_source"],
        "p_class": tinfo["p_class"],
        "target_minimum_illuminance_lx": tinfo["target_minimum_illuminance_lx"],
        "photometric_max_spacing_m": s_max,
        "s_over_h_at_photometric_max": s_max / height,
        "max_s_over_h": ratio,
        "max_s_over_h_label": MAX_S_OVER_H_LABEL,
        "s_over_h_cap_spacing_m": cap,
        "recommended_spacing_m": s_rec,
        "binding_constraint": binding,
        "s_over_h_at_recommended": s_rec / height,
        "achieved_average_illuminance_lx": achieved,
        "poles": poles,
        "pole_count_rules": dict(POLE_COUNT_RULES),
        "matching_product_categories": _matching_products(),
        "engineering_guides": engineering_guides("pedestrian"),
        "example_products": example_products("pedestrian"),
        "formulas": {
            "photometric_max_spacing": "S_max = Phi * n * UF * MF / (E_target * W)",
            "recommended_spacing": "S_rec = min(S_max, H * max_S_over_H)",
            "achieved_average_illuminance": "E_avg = Phi * n * UF * MF / (S_rec * W)",
        },
        "notes": notes,
        "preliminary_note": PRELIMINARY_LABEL,
    }
