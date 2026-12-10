#!/usr/bin/env python3
"""Worked examples for the street lighting calculator.

Run from the repository root:

    python examples/cli_example.py

You can also call the same cases from the command line, for example:

    python -m street_lighting_calculator illuminance --flux 18000 --uf 0.48 --mf 0.80 --spacing 32 --width 7
    python -m street_lighting_calculator class M3
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from street_lighting_calculator import (
    average_illuminance,
    get_lighting_class,
    luminaires_for_area,
    spacing_capped_by_ratio,
    suggest_lighting_class,
    suggest_mast_grid,
    suggest_mounting_height,
)


def main() -> None:
    print("=== Example A — lighting class M3 (indicative EN 13201-2 / CIE 115) ===")
    m3 = get_lighting_class("M3")
    print(
        f"M3 average luminance {m3.average_luminance_cd_m2} cd/m2, "
        f"Uo {m3.overall_uniformity_uo}, Ul {m3.longitudinal_uniformity_ul}, "
        f"approx. illuminance {m3.approximate_illuminance_lx} lx at q0 = 0.07."
    )
    print()

    print("=== Example B — lumen method, single-sided road ===")
    e = average_illuminance(
        luminous_flux_lm=18000,
        utilization_factor=0.48,
        maintenance_factor=0.80,
        spacing_m=32,
        width_m=7,
        luminaires_per_span=1,
    )
    print(
        f"Phi=18000 lm, UF=0.48, MF=0.80, S=32 m, W=7 m, n=1 -> "
        f"E_avg = {e.average_illuminance_lx:.3f} lx "
        f"(useful flux {e.useful_flux_lm:.0f} lm over {e.area_m2:.0f} m2)."
    )
    print()

    print("=== Example C — spacing for 15 lx, capped by S/H = 4 ===")
    capped = spacing_capped_by_ratio(
        luminous_flux_lm=18000,
        utilization_factor=0.48,
        maintenance_factor=0.80,
        target_e_avg_lx=15,
        width_m=7,
        mounting_height_m=10,
        arrangement="opposite",
        max_s_over_h=4.0,
    )
    print(
        f"Photometric S_max = {capped['photometric_max_spacing_m']:.2f} m, "
        f"S/H cap = {capped['uniformity_cap_spacing_m']:.1f} m, "
        f"binding constraint = {capped['binding_constraint']}, "
        f"recommended S = {capped['recommended_spacing_m']:.2f} m, "
        f"achieved E_avg = {capped['achieved_average_illuminance_lx']:.2f} lx."
    )
    print()

    print("=== Example D — high-mast area, 120 m by 80 m at 20 lx ===")
    area = luminaires_for_area(
        target_e_avg_lx=20,
        area_m2=120 * 80,
        luminous_flux_lm=90000,
        utilization_factor=0.55,
        maintenance_factor=0.75,
        luminaires_per_mast=6,
    )
    grid = suggest_mast_grid(120, 80, 25, 3.0)
    print(
        f"Lumen method: {area.exact_luminaire_count:.2f} -> "
        f"{area.luminaires_required} luminaires, "
        f"{area.masts_required} mast(s) photometrically "
        f"(achieved {area.achieved_illuminance_lx:.2f} lx with "
        f"{area.installed_luminaires} installed heads)."
    )
    print(
        f"Geometric grid at H=25 m, S/H=3: {grid.total_masts} masts "
        f"({grid.masts_along_length} x {grid.masts_along_width}). "
        "Use the more conservative count, then verify photometrically."
    )
    print()

    print("=== Example E — simplified class suggestion and mounting height ===")
    suggestion = suggest_lighting_class(
        "traffic_route", design_speed_kmh=50, traffic_volume="high"
    )
    height = suggest_mounting_height(7, "single_sided")
    print(f"Suggested class: {suggestion.suggested_class} ({suggestion.rationale})")
    print(
        f"For a 7 m carriageway, single-sided, suggested H = "
        f"{height.suggested_height_m} m, planning spacing = {height.suggested_spacing_m} m."
    )


if __name__ == "__main__":
    main()
