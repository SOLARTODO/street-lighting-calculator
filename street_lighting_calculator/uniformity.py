"""Uniformity quick check from a small point grid (v2.2.0).

What it does
------------
Takes horizontal illuminance values (lx) at the calculation points of a small
rectangular grid - from a manufacturer photometric file, a point-by-point
program or a site measurement - and reports

* E_avg, E_min, E_max over all points,
* overall uniformity Uo = E_min / E_avg,
* diversity ratio E_min / E_max,
* per-row E_min, E_avg, E_max and row ratio E_min / E_max (a quick longitudinal
  indication when each row runs along the road or path),
* the location of the lowest point,
* an optional pass / fail against targets: a C- or P-class from the indicative
  table, or your own E_avg, E_min and Uo targets.

Method
------
E_avg = mean of all points (equal-area grid assumed), Uo = E_min / E_avg.
For M classes the criteria are luminance based, so give your own illuminance
targets instead. The result is an indication from the points you entered; it is
not a replacement for the full EN 13201-3 / CIE 140 point-by-point calculation.

Lighting only. No prices, no PV generation, battery or autonomy sizing.

Preliminary selection reference only; construction must follow
project-issued construction drawings.
"""

from __future__ import annotations

import math
import re

from .classes import get_lighting_class
from .labels import PRELIMINARY_LABEL
from .products import PRODUCT_CATEGORIES, engineering_guides

MAX_POINTS = 2500
UNIFORMITY_CATEGORY_IDS = ("smart-streetlight", "led-street-light-head")
UNIFORMITY_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights for roads and pathways; ask for the photometric file to run the full point-by-point check.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways.",
}

METHOD_NOTE = (
    "Uo and the other ratios come only from the points you entered. A coarse grid can "
    "miss the true minimum; use the point density required by EN 13201-3 / CIE 140 "
    "for the final check."
)


def parse_grid(text: str) -> list[list[float]]:
    """Parse rows of numbers (one row per line; commas, semicolons, tabs or spaces between values)."""
    rows: list[list[float]] = []
    for line in str(text).replace("\r", "\n").split("\n"):
        parts = [p for p in re.split(r"[,;\s]+", line.strip()) if p]
        if not parts:
            continue
        try:
            rows.append([float(p) for p in parts])
        except ValueError as exc:
            raise ValueError(f"Grid values must be numbers, got {line.strip()!r}.") from exc
    return rows


def uniformity_check(
    grid,
    class_id: str | None = None,
    e_avg_target_lx: float | None = None,
    e_min_target_lx: float | None = None,
    uo_target: float | None = None,
) -> dict:
    """Uniformity quick check for a rectangular grid of illuminance values (lx)."""
    if isinstance(grid, str):
        grid = parse_grid(grid)
    rows = [[float(v) for v in r] for r in (grid or [])]
    if not rows or not all(rows):
        raise ValueError("Give at least one row of illuminance values.")
    width = len(rows[0])
    if any(len(r) != width for r in rows):
        raise ValueError("Every grid row must have the same number of values.")
    n = len(rows) * width
    if n < 2:
        raise ValueError("Give at least two points.")
    if n > MAX_POINTS:
        raise ValueError(f"At most {MAX_POINTS} points are supported, got {n}.")
    for r in rows:
        for v in r:
            if not math.isfinite(v) or v < 0:
                raise ValueError(f"Illuminance values must be zero or positive numbers, got {v!r}.")

    flat = [v for r in rows for v in r]
    e_avg = sum(flat) / n
    e_min = min(flat)
    e_max = max(flat)
    if e_avg <= 0:
        raise ValueError("All values are zero; enter the illuminance at each point.")
    uo = e_min / e_avg
    diversity = e_min / e_max
    low_row = low_col = 0
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            if v == e_min:
                low_row, low_col = i + 1, j + 1
                break
        else:
            continue
        break

    row_stats = []
    for i, r in enumerate(rows):
        lo, hi, av = min(r), max(r), sum(r) / len(r)
        row_stats.append({
            "row": i + 1,
            "e_min_lx": lo,
            "e_avg_lx": av,
            "e_max_lx": hi,
            "min_over_max": (lo / hi) if hi > 0 else 0.0,
        })

    class_info = None
    if class_id not in (None, ""):
        crit = get_lighting_class(class_id)
        if crit.family == "M":
            raise ValueError(
                "M classes are luminance based; choose a C or P class or enter your own illuminance targets."
            )
        class_info = crit
        if e_avg_target_lx is None:
            e_avg_target_lx = crit.average_illuminance_lx
        if e_min_target_lx is None:
            e_min_target_lx = crit.minimum_illuminance_lx
        if uo_target is None:
            uo_target = crit.overall_uniformity_uo
    for name, val in (("e_avg_target_lx", e_avg_target_lx), ("e_min_target_lx", e_min_target_lx), ("uo_target", uo_target)):
        if val is not None and (not math.isfinite(float(val)) or float(val) <= 0):
            raise ValueError(f"{name} must be a positive number, got {val!r}.")
    if uo_target is not None and float(uo_target) > 1:
        raise ValueError(f"uo_target must be at most 1, got {uo_target!r}.")

    checks = []
    if e_avg_target_lx is not None:
        t = float(e_avg_target_lx)
        checks.append({"name": "E_avg", "value": e_avg, "target": t, "relation": ">=", "unit": "lx", "pass": e_avg >= t})
    if e_min_target_lx is not None:
        t = float(e_min_target_lx)
        checks.append({"name": "E_min", "value": e_min, "target": t, "relation": ">=", "unit": "lx", "pass": e_min >= t})
    if uo_target is not None:
        t = float(uo_target)
        checks.append({"name": "Uo", "value": uo, "target": t, "relation": ">=", "unit": "", "pass": uo >= t})
    overall = None if not checks else all(c["pass"] for c in checks)

    notes = [METHOD_NOTE]
    if class_info is not None:
        notes.append(class_info.source_note)
    if n < 9:
        notes.append("Fewer than 9 points: treat the ratios as a rough indication only.")
    if checks:
        notes.append("Pass / fail compares the entered points with indicative targets only.")
    notes.append("Lighting only: no PV generation, battery or autonomy sizing, no prices.")

    return {
        "mode": "uniformity_check",
        "rows": len(rows),
        "columns": width,
        "points": n,
        "e_avg_lx": e_avg,
        "e_min_lx": e_min,
        "e_max_lx": e_max,
        "overall_uniformity_uo": uo,
        "min_over_max": diversity,
        "lowest_point": {"row": low_row, "column": low_col},
        "row_stats": row_stats,
        "lighting_class": class_info.class_id if class_info is not None else None,
        "checks": checks,
        "all_checks_pass": overall,
        "matching_product_categories": [
            {
                "category_id": cid,
                "label": PRODUCT_CATEGORIES[cid]["label"],
                "url": PRODUCT_CATEGORIES[cid]["url"],
                "reason": UNIFORMITY_CATEGORY_REASONS[cid],
            }
            for cid in UNIFORMITY_CATEGORY_IDS
        ],
        "engineering_guides": engineering_guides("road"),
        "formulas": {
            "e_avg": "E_avg = sum(E_i) / n",
            "uo": "Uo = E_min / E_avg",
            "min_over_max": "E_min / E_max",
        },
        "notes": notes,
        "preliminary_note": PRELIMINARY_LABEL,
    }
