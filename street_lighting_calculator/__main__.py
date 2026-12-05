"""Command-line interface for the street lighting calculator."""

from __future__ import annotations

import argparse
import json
import sys

from . import (
    average_illuminance,
    check_layout,
    get_lighting_class,
    list_classes,
    luminaires_for_area,
    max_pole_spacing,
    spacing_capped_by_ratio,
    suggest_lighting_class,
    suggest_mast_grid,
    suggest_mounting_height,
    suggest_models,
    suggest_product_categories,
)
from .export import FORMATS, export_text
from .models import PRELIMINARY_LABEL
from .units import QUANTITIES, UNIT_SYSTEMS, add_imperial, from_metric, to_metric


def _add_lumen_args(p: argparse.ArgumentParser, *, spacing: bool, target: bool) -> None:
    p.add_argument("--flux", type=float, required=True, help="Luminaire luminous flux in lumens.")
    p.add_argument("--uf", type=float, required=True, help="Utilization factor (0 to 1).")
    p.add_argument("--mf", type=float, required=True, help="Maintenance factor (0 to 1).")
    p.add_argument("--width", type=float, required=True, help="Lit width in metres.")
    p.add_argument("--n", type=int, default=1, help="Luminaires per span (1=single-sided, 2=opposite/staggered).")
    if spacing:
        p.add_argument("--spacing", type=float, required=True, help="Pole spacing in metres.")
    if target:
        p.add_argument("--e-avg", type=float, required=True, help="Target average illuminance in lux.")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="street-lighting-calculator",
        description=(
            "Open-source street and area lighting calculator: lighting class, "
            "average illuminance, pole spacing, layout, high-mast and mounting height."
        ),
    )
    parser.add_argument(
        "--units", choices=UNIT_SYSTEMS, default="metric",
        help="Unit system for inputs: metric (m, m2, lx, km/h) or imperial (ft, ft2, fc, mph). "
             "With imperial, results also carry *_ft, *_ft2 and *_fc values next to the metric ones.",
    )
    parser.add_argument(
        "--format", choices=FORMATS, default=None,
        help="Export format: json or csv (field,value rows). Default: plain JSON as before. "
             "Exports wrap the result with tool, version, publisher, units, sources and the preliminary note.",
    )
    parser.add_argument(
        "--output", "-o", default=None,
        help="Write the export to this file instead of standard output (implies --format json when unset).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_class = sub.add_parser("class", help="Look up an indicative lighting class (M, C or P).")
    p_class.add_argument("class_id", help="Class id, for example M3, C2 or P4.")
    p_class.add_argument("--q0", type=float, default=0.07, help="Average luminance coefficient for M-class lux estimate.")

    p_list = sub.add_parser("list-classes", help="List indicative classes.")
    p_list.add_argument("--family", choices=["M", "C", "P"], default=None)

    p_sug = sub.add_parser("suggest-class", help="Simplified class suggestion (not the official procedure).")
    p_sug.add_argument("--area-type", required=True, choices=["traffic_route", "conflict_area", "pedestrian_or_residential"])
    p_sug.add_argument("--speed", type=float, default=None, help="Design speed in km/h.")
    p_sug.add_argument("--volume", default="medium", choices=["low", "medium", "high"])
    p_sug.add_argument("--complexity", default="medium", choices=["low", "medium", "high"])
    p_sug.add_argument("--pedestrians", default="medium", choices=["low", "medium", "high"])
    p_sug.add_argument("--q0", type=float, default=0.07)

    p_e = sub.add_parser("illuminance", help="Average illuminance by the lumen method.")
    _add_lumen_args(p_e, spacing=True, target=False)

    p_s = sub.add_parser("spacing", help="Maximum pole spacing for a target average illuminance.")
    _add_lumen_args(p_s, spacing=False, target=True)

    p_cap = sub.add_parser("spacing-capped", help="Spacing limited by both E_avg and an S/H cap.")
    _add_lumen_args(p_cap, spacing=False, target=True)
    p_cap.add_argument("--height", type=float, required=True, help="Mounting height in metres.")
    p_cap.add_argument("--arrangement", default="single_sided", choices=["single_sided", "staggered", "opposite"])
    p_cap.add_argument("--max-s-over-h", type=float, default=4.0)

    p_lay = sub.add_parser("layout", help="Check spacing-to-height and width-to-height ratios.")
    p_lay.add_argument("--spacing", type=float, required=True)
    p_lay.add_argument("--height", type=float, required=True)
    p_lay.add_argument("--width", type=float, required=True)
    p_lay.add_argument("--arrangement", default="single_sided", choices=["single_sided", "staggered", "opposite"])

    p_hm = sub.add_parser("high-mast", help="Luminaire and mast count for an area.")
    p_hm.add_argument("--e-avg", type=float, required=True)
    p_hm.add_argument("--area", type=float, required=True, help="Area in square metres.")
    p_hm.add_argument("--flux", type=float, required=True)
    p_hm.add_argument("--uf", type=float, required=True)
    p_hm.add_argument("--mf", type=float, required=True)
    p_hm.add_argument("--per-mast", type=int, default=6)
    p_hm.add_argument("--length", type=float, default=None, help="Optional site length in metres (for a grid).")
    p_hm.add_argument("--width", type=float, default=None, help="Optional site width in metres (for a grid).")
    p_hm.add_argument("--height", type=float, default=None, help="Optional mast height in metres (for a grid).")
    p_hm.add_argument("--s-over-h", type=float, default=3.0)

    p_prod = sub.add_parser(
        "products",
        help="Matching SOLARTODO product category pages for an application and height.",
    )
    p_prod.add_argument(
        "application",
        help="road, conflict_area, pedestrian, area (or a class family M / C / P).",
    )
    p_prod.add_argument("--height", type=float, default=None, help="Mounting height in metres (optional).")

    p_mod = sub.add_parser(
        "models",
        help="LANGLIDE street-lighting models with CAD DXF, IES and IFC4 download links.",
    )
    p_mod.add_argument("application", help="road, conflict_area, pedestrian, area (or a class family M / C / P).")
    p_mod.add_argument("--height", type=float, default=None, help="Mounting height (in --units); closest models first.")

    p_cv = sub.add_parser("convert", help="Convert a value between metric and imperial.")
    p_cv.add_argument("quantity", choices=sorted(QUANTITIES))
    p_cv.add_argument("value", type=float)
    p_cv.add_argument("--to", dest="to_system", choices=UNIT_SYSTEMS, default=None,
                      help="Target system (default: the opposite of --units).")

    p_h = sub.add_parser("height", help="Indicative mounting height versus road width.")
    p_h.add_argument("--width", type=float, required=True)
    p_h.add_argument("--arrangement", default="single_sided", choices=["single_sided", "staggered", "opposite", "high_mast"])
    p_h.add_argument("--s-over-h", type=float, default=3.5)

    return parser


#: argparse attribute -> quantity, for inputs that change with the unit system.
_INPUT_QUANTITY = {
    "spacing": "length", "width": "length", "height": "length", "length": "length",
    "area": "area", "e_avg": "illuminance", "speed": "speed",
}


def _inputs_to_metric(args: argparse.Namespace) -> None:
    if args.units == "metric" or args.cmd == "convert":
        return
    for name, quantity in _INPUT_QUANTITY.items():
        value = getattr(args, name, None)
        if value is not None:
            setattr(args, name, to_metric(quantity, value, args.units))


def _emit(obj: object, units: str = "metric", fmt: str | None = None,
          output: str | None = None, command: str | None = None) -> None:
    if units == "imperial":
        obj = add_imperial(obj)
    if fmt or output:
        text = export_text(obj, fmt or "json", command, units)
        if output:
            with open(output, "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
            print(f"wrote {output}", file=sys.stderr)
        else:
            sys.stdout.write(text)
        return
    if isinstance(obj, dict):
        obj = {**obj, "preliminary_note": PRELIMINARY_LABEL}
    else:
        print(PRELIMINARY_LABEL, file=sys.stderr)
    print(json.dumps(obj, indent=2, sort_keys=False))


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        _inputs_to_metric(args)
        def _print(obj: object) -> None:
            _emit(obj, args.units, args.format, args.output, args.cmd)

        if args.cmd == "class":
            _print(get_lighting_class(args.class_id, q0=args.q0).as_dict())
        elif args.cmd == "list-classes":
            _print([c.as_dict() for c in list_classes(args.family)])
        elif args.cmd == "suggest-class":
            _print(
                suggest_lighting_class(
                    area_type=args.area_type,
                    design_speed_kmh=args.speed,
                    traffic_volume=args.volume,
                    complexity=args.complexity,
                    pedestrian_activity=args.pedestrians,
                    q0=args.q0,
                ).as_dict()
            )
        elif args.cmd == "illuminance":
            _print(
                average_illuminance(
                    args.flux, args.uf, args.mf, args.spacing, args.width, args.n
                ).as_dict()
            )
        elif args.cmd == "spacing":
            _print(
                max_pole_spacing(
                    args.flux, args.uf, args.mf, args.e_avg, args.width, args.n
                ).as_dict()
            )
        elif args.cmd == "spacing-capped":
            _print(
                spacing_capped_by_ratio(
                    luminous_flux_lm=args.flux,
                    utilization_factor=args.uf,
                    maintenance_factor=args.mf,
                    target_e_avg_lx=args.e_avg,
                    width_m=args.width,
                    mounting_height_m=args.height,
                    arrangement=args.arrangement,
                    max_s_over_h=args.max_s_over_h,
                )
            )
        elif args.cmd == "layout":
            _print(check_layout(args.spacing, args.height, args.width, args.arrangement).as_dict())
        elif args.cmd == "high-mast":
            payload: dict[str, object] = luminaires_for_area(
                args.e_avg, args.area, args.flux, args.uf, args.mf, args.per_mast
            ).as_dict()
            if args.length and args.width and args.height:
                payload["grid"] = suggest_mast_grid(
                    args.length, args.width, args.height, args.s_over_h
                ).as_dict()
            _print(payload)
        elif args.cmd == "height":
            _print(
                suggest_mounting_height(
                    args.width, args.arrangement, args.s_over_h
                ).as_dict()
            )
        elif args.cmd == "products":
            _print(suggest_product_categories(args.application, args.height))
        elif args.cmd == "models":
            _print(suggest_models(args.application, args.height))
        elif args.cmd == "convert":
            src = args.units
            dst = args.to_system or ("imperial" if src == "metric" else "metric")
            metric_value = to_metric(args.quantity, args.value, src)
            _print({
                "quantity": args.quantity,
                "input": {"value": args.value, "unit": QUANTITIES[args.quantity][0 if src == "metric" else 1]},
                "output": {
                    "value": from_metric(args.quantity, metric_value, dst),
                    "unit": QUANTITIES[args.quantity][0 if dst == "metric" else 1],
                },
            })
        else:
            return 2
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
