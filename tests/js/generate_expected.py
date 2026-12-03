#!/usr/bin/env python3
"""Dump Python package outputs for the JS comparison tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from street_lighting_calculator import (  # noqa: E402
    average_illuminance,
    check_layout,
    get_lighting_class,
    list_classes,
    luminance_to_approx_illuminance,
    luminaires_for_area,
    luminaires_per_span_for,
    max_pole_spacing,
    recommended_spacing,
    required_luminous_flux,
    spacing_capped_by_ratio,
    suggest_arrangement,
    suggest_lighting_class,
    suggest_mast_grid,
    suggest_mounting_height,
    suggest_product_categories,
)


def case(name: str, fn: str, args: list, expected) -> dict:
    return {"name": name, "fn": fn, "args": args, "expected": expected}


def main() -> None:
    cases: list[dict] = []

    for cid in [
        "M1", "M2", "M3", "M4", "M5", "M6",
        "C0", "C1", "C2", "C3", "C4", "C5",
        "P1", "P2", "P3", "P4", "P5", "P6",
        "m3",
    ]:
        cases.append(case("class_" + cid, "get_lighting_class", [cid], get_lighting_class(cid).as_dict()))

    cases.append(case(
        "class_M3_q0_0.10",
        "get_lighting_class",
        ["M3", 0.10],
        get_lighting_class("M3", q0=0.10).as_dict(),
    ))
    cases.append(case(
        "list_all",
        "list_classes",
        [None],
        [c.as_dict() for c in list_classes()],
    ))
    cases.append(case("list_M", "list_classes", ["M"], [c.as_dict() for c in list_classes("M")]))
    cases.append(case(
        "L_to_E",
        "luminance_to_approx_illuminance",
        [1.0, 0.07],
        luminance_to_approx_illuminance(1.0, 0.07),
    ))

    suggest_inputs = [
        ("sug_M3_urban", ["traffic_route", 50, "high", "medium", "medium", 0.07]),
        ("sug_M_highspeed", ["traffic_route", 100, "high", "high", "medium", 0.07]),
        ("sug_M_nospeed", ["traffic_route", None, "medium", "medium", "medium", 0.07]),
        ("sug_M_low", ["traffic_route", 25, "low", "low", "medium", 0.07]),
        ("sug_M_80", ["traffic_route", 80, "medium", "medium", "medium", 0.07]),
        ("sug_M_40", ["traffic_route", 40, "medium", "high", "medium", 0.07]),
        ("sug_C1", ["conflict_area", 50, "high", "high", "medium", 0.07]),
        ("sug_C0", ["conflict_area", 90, "high", "high", "medium", 0.07]),
        ("sug_C_slow", ["conflict_area", 20, "low", "low", "medium", 0.07]),
        ("sug_P5", ["pedestrian_or_residential", None, "low", "low", "medium", 0.07]),
        ("sug_P_high", ["pedestrian_or_residential", None, "high", "high", "high", 0.07]),
    ]
    for name, args in suggest_inputs:
        cases.append(case(
            name,
            "suggest_lighting_class",
            args,
            suggest_lighting_class(
                args[0],
                design_speed_kmh=args[1],
                traffic_volume=args[2],
                complexity=args[3],
                pedestrian_activity=args[4],
                q0=args[5],
            ).as_dict(),
        ))

    e = average_illuminance(18000, 0.48, 0.80, 32, 7, 1)
    cases.append(case("E_worked", "average_illuminance", [18000, 0.48, 0.80, 32, 7, 1], e.as_dict()))
    cases.append(case(
        "S_worked_opposite",
        "max_pole_spacing",
        [18000, 0.48, 0.80, 15, 7, 2],
        max_pole_spacing(18000, 0.48, 0.80, 15, 7, 2).as_dict(),
    ))
    cases.append(case(
        "flux_roundtrip",
        "required_luminous_flux",
        [e.average_illuminance_lx, 0.48, 0.80, 32, 7, 1],
        required_luminous_flux(e.average_illuminance_lx, 0.48, 0.80, 32, 7, 1),
    ))
    cases.append(case(
        "flux_direct",
        "required_luminous_flux",
        [15, 0.45, 0.80, 30, 7, 1],
        required_luminous_flux(15, 0.45, 0.80, 30, 7, 1),
    ))

    cases.append(case("spacing_rec", "recommended_spacing", [10, 3.5], recommended_spacing(10, 3.5)))
    cases.append(case(
        "layout_ok",
        "check_layout",
        [32, 10, 7, "single_sided"],
        check_layout(32, 10, 7, "single_sided").as_dict(),
    ))
    cases.append(case(
        "layout_review",
        "check_layout",
        [45, 10, 7, "single_sided"],
        check_layout(45, 10, 7, "single_sided").as_dict(),
    ))
    cases.append(case(
        "layout_poor",
        "check_layout",
        [55, 10, 7, "single_sided"],
        check_layout(55, 10, 7, "single_sided").as_dict(),
    ))
    cases.append(case(
        "layout_wide",
        "check_layout",
        [30, 8, 14, "single_sided"],
        check_layout(30, 8, 14, "single_sided").as_dict(),
    ))
    cases.append(case(
        "layout_staggered",
        "check_layout",
        [35, 10, 18, "staggered"],
        check_layout(35, 10, 18, "staggered").as_dict(),
    ))
    cases.append(case(
        "layout_opposite_wide",
        "check_layout",
        [36, 10, 24, "opposite"],
        check_layout(36, 10, 24, "opposite").as_dict(),
    ))
    cases.append(case("n_single", "luminaires_per_span_for", ["single-sided"], luminaires_per_span_for("single-sided")))
    cases.append(case("n_opp", "luminaires_per_span_for", ["opposite"], luminaires_per_span_for("opposite")))

    cases.append(case(
        "capped_binds_ratio",
        "spacing_capped_by_ratio",
        [18000, 0.48, 0.80, 15, 7, 10, "opposite", 4.0],
        spacing_capped_by_ratio(18000, 0.48, 0.80, 15, 7, 10, "opposite", 4.0),
    ))
    cases.append(case(
        "capped_binds_photometric",
        "spacing_capped_by_ratio",
        [8000, 0.40, 0.70, 20, 8, 10, "single_sided", 4.0],
        spacing_capped_by_ratio(8000, 0.40, 0.70, 20, 8, 10, "single_sided", 4.0),
    ))

    cases.append(case(
        "hm_worked",
        "luminaires_for_area",
        [20, 9600, 90000, 0.55, 0.75, 6],
        luminaires_for_area(20, 9600, 90000, 0.55, 0.75, 6).as_dict(),
    ))
    cases.append(case(
        "hm_two_masts",
        "luminaires_for_area",
        [20, 15000, 90000, 0.55, 0.75, 6],
        luminaires_for_area(20, 15000, 90000, 0.55, 0.75, 6).as_dict(),
    ))
    cases.append(case(
        "grid_worked",
        "suggest_mast_grid",
        [120, 80, 25, 3.0],
        suggest_mast_grid(120, 80, 25, 3.0).as_dict(),
    ))
    cases.append(case(
        "grid_small",
        "suggest_mast_grid",
        [40, 40, 25, 3.0],
        suggest_mast_grid(40, 40, 25, 3.0).as_dict(),
    ))

    cases.append(case("arr_7_10", "suggest_arrangement", [7, 10], suggest_arrangement(7, 10)))
    cases.append(case("arr_18_10", "suggest_arrangement", [18, 10], suggest_arrangement(18, 10)))
    cases.append(case("arr_12_10", "suggest_arrangement", [12, 10], suggest_arrangement(12, 10)))

    for width, arr in [
        (7, "single_sided"),
        (8, "single_sided"),
        (14, "single_sided"),
        (10, "staggered"),
        (7, "staggered"),
        (16, "opposite"),
        (80, "high_mast"),
        (6, "single_sided"),
        (20, "opposite"),
        (30, "high_mast"),
    ]:
        cases.append(case(
            "height_" + arr + "_" + str(width),
            "suggest_mounting_height",
            [width, arr, 3.5],
            suggest_mounting_height(width, arr, 3.5).as_dict(),
        ))

    for name, args in [
        ("prod_road_10", ["road", 10]),
        ("prod_road_13", ["road", 13]),
        ("prod_road_none", ["road", None]),
        ("prod_conflict_9", ["conflict_area", 9]),
        ("prod_ped_4", ["pedestrian", 4]),
        ("prod_ped_none", ["pedestrian", None]),
        ("prod_ped_6", ["pedestrian", 6]),
        ("prod_area", ["area", None]),
        ("prod_road_20", ["road", 20]),
        ("prod_family_P", ["P", 3.5]),
        ("prod_family_M", ["M", 12]),
    ]:
        cases.append(case(name, "suggest_product_categories", args, suggest_product_categories(*args)))

    Path(__file__).with_name("expected.json").write_text(
        json.dumps(cases, indent=2, allow_nan=False)
    )
    print("wrote", len(cases), "cases")


if __name__ == "__main__":
    main()
