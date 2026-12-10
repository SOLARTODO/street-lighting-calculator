"""Gradio app for the SOLARTODO street lighting calculator.

This file is the Hugging Face Space entry point (see the README front matter).
It can also be run locally:  python app.py
"""

from __future__ import annotations

from pathlib import Path

import gradio as gr

from street_lighting_calculator import (
    PRELIMINARY_LABEL,
    STANDARD_NOTE,
    average_illuminance,
    check_layout,
    get_lighting_class,
    list_classes,
    luminaires_for_area,
    spacing_capped_by_ratio,
    suggest_lighting_class,
    suggest_mast_grid,
    suggest_mounting_height,
)

ROOT = Path(__file__).resolve().parent
LOGO = ROOT / "assets" / "logo.png"
CLASS_CHOICES = [c.class_id for c in list_classes()]
AREA_CHOICES = ["traffic_route", "conflict_area", "pedestrian_or_residential"]
LEVELS = ["low", "medium", "high"]
ARRANGEMENTS = ["single_sided", "staggered", "opposite"]
HEIGHT_ARRANGEMENTS = ARRANGEMENTS + ["high_mast"]

DISCLAIMER = (
    "Preliminary and educational use only. Figures labelled indicative follow "
    "values commonly associated with EN 13201-2 and CIE 115 — confirm them in "
    "the current official standards. The lumen method gives average illuminance, "
    "not uniformity, glare or luminance. Finish every project with a "
    "point-by-point calculation (EN 13201-3 / CIE 140) using manufacturer photometry."
)


def _fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}"


def _lines(rows: list[tuple[str, str]]) -> str:
    body = "\n".join(f"- **{k}:** {v}" for k, v in rows)
    return body + f"\n\n*{DISCLAIMER}*\n\n**{PRELIMINARY_LABEL}**"


def run_class_lookup(class_id: str, q0: float) -> str:
    try:
        c = get_lighting_class(class_id, q0=q0)
    except ValueError as exc:
        return f"**Error:** {exc}"
    rows = [
        ("Class", f"{c.class_id} ({c.family} family, {c.quantity})"),
        ("Description", c.description),
    ]
    if c.average_luminance_cd_m2 is not None:
        rows.append(("Maintained average luminance L_avg", f"{_fmt(c.average_luminance_cd_m2, 2)} cd/m2"))
    if c.average_illuminance_lx is not None:
        rows.append(("Maintained average illuminance E_avg", f"{_fmt(c.average_illuminance_lx, 2)} lx"))
    if c.overall_uniformity_uo is not None:
        label = "Overall uniformity Uo"
        if c.family == "P":
            label = "Implied Emin / E_avg (from the P-class pair)"
        rows.append((label, _fmt(c.overall_uniformity_uo, 3)))
    if c.longitudinal_uniformity_ul is not None:
        rows.append(("Longitudinal uniformity Ul", _fmt(c.longitudinal_uniformity_ul, 2)))
    if c.minimum_illuminance_lx is not None:
        rows.append(("Minimum illuminance Emin", f"{_fmt(c.minimum_illuminance_lx, 2)} lx"))
    if c.family == "M" and c.approximate_illuminance_lx is not None:
        rows.append(
            (
                "Approximate average illuminance",
                f"{_fmt(c.approximate_illuminance_lx, 2)} lx  (E approx. = L_avg / q0, q0 = {q0})",
            )
        )
    rows.append(("Source", c.source_note))
    return _lines(rows)


def run_class_suggest(
    area_type: str,
    speed: float | None,
    volume: str,
    complexity: str,
    pedestrians: str,
    q0: float,
) -> str:
    speed_val: float | None = None if speed is None or speed == 0 else float(speed)
    try:
        result = suggest_lighting_class(
            area_type=area_type,
            design_speed_kmh=speed_val,
            traffic_volume=volume,
            complexity=complexity,
            pedestrian_activity=pedestrians,
            q0=q0,
        )
    except ValueError as exc:
        return f"**Error:** {exc}"
    c = result.criteria
    target = (
        f"{c.average_luminance_cd_m2} cd/m2"
        if c.average_luminance_cd_m2 is not None
        else f"{c.average_illuminance_lx} lx"
    )
    return _lines(
        [
            ("Suggested class", result.suggested_class),
            ("Family", result.family),
            ("Target quantity", f"{c.quantity}: {target}"),
            ("Rationale", result.rationale),
            ("Nearby classes to review", ", ".join(result.alternatives) or "none"),
            ("Caveats", result.caveats),
        ]
    )


def run_illuminance(flux: float, uf: float, mf: float, spacing: float, width: float, n: int) -> str:
    try:
        r = average_illuminance(flux, uf, mf, spacing, width, int(n))
    except ValueError as exc:
        return f"**Error:** {exc}"
    return _lines(
        [
            ("Formula", r.formula),
            ("Average illuminance E_avg", f"{_fmt(r.average_illuminance_lx, 3)} lx"),
            ("Useful flux (Phi * n * UF * MF)", f"{_fmt(r.useful_flux_lm, 1)} lm"),
            ("Lit area (S * W)", f"{_fmt(r.area_m2, 2)} m2"),
            ("Inputs", f"Phi={flux:g} lm, n={int(n)}, UF={uf}, MF={mf}, S={spacing:g} m, W={width:g} m"),
        ]
    )


def run_spacing(
    flux: float,
    uf: float,
    mf: float,
    target: float,
    width: float,
    height: float,
    arrangement: str,
    max_s_over_h: float,
) -> str:
    try:
        r = spacing_capped_by_ratio(
            luminous_flux_lm=flux,
            utilization_factor=uf,
            maintenance_factor=mf,
            target_e_avg_lx=target,
            width_m=width,
            mounting_height_m=height,
            arrangement=arrangement,
            max_s_over_h=max_s_over_h,
        )
    except ValueError as exc:
        return f"**Error:** {exc}"
    layout = r["layout"]
    flags = layout["flags"] or ["No ratio flags at the recommended spacing."]
    return _lines(
        [
            ("Arrangement", f"{r['arrangement']} (n = {r['luminaires_per_span']})"),
            ("Photometric maximum spacing (lumen method)", f"{_fmt(r['photometric_max_spacing_m'], 2)} m"),
            ("Uniformity cap (H * max S/H)", f"{_fmt(r['uniformity_cap_spacing_m'], 2)} m"),
            ("Recommended spacing (tighter of the two)", f"{_fmt(r['recommended_spacing_m'], 2)} m"),
            ("Binding constraint", str(r["binding_constraint"])),
            ("Achieved average illuminance at recommended S", f"{_fmt(r['achieved_average_illuminance_lx'], 2)} lx"),
            ("S/H at recommended spacing", _fmt(layout["spacing_to_height"], 2)),
            ("W/H", _fmt(layout["width_to_height"], 2)),
            ("Layout notes", " ".join(flags)),
            ("Comment", str(r["note"])),
        ]
    )


def run_layout(spacing: float, height: float, width: float, arrangement: str) -> str:
    try:
        r = check_layout(spacing, height, width, arrangement)
    except ValueError as exc:
        return f"**Error:** {exc}"
    flags = list(r.flags) or ["No ratio flags."]
    return _lines(
        [
            ("Arrangement", r.arrangement),
            ("Luminaires per span n", str(r.luminaires_per_span)),
            ("Spacing-to-height S/H", _fmt(r.spacing_to_height, 2)),
            ("Width-to-height W/H", _fmt(r.width_to_height, 2)),
            ("Preliminary ratio check", "pass" if r.ok_for_preliminary_use else "review needed"),
            ("Flags", " ".join(flags)),
            ("Notes", " ".join(r.notes)),
        ]
    )


def run_high_mast(
    target: float,
    length: float,
    width: float,
    flux: float,
    uf: float,
    mf: float,
    per_mast: int,
    height: float,
    s_over_h: float,
) -> str:
    try:
        area = length * width
        r = luminaires_for_area(target, area, flux, uf, mf, int(per_mast))
        grid = suggest_mast_grid(length, width, height, s_over_h)
    except ValueError as exc:
        return f"**Error:** {exc}"
    conservative = max(r.masts_required, grid.total_masts)
    return _lines(
        [
            ("Site area", f"{_fmt(area, 1)} m2 ({length:g} m by {width:g} m)"),
            ("Formula", r.formula),
            ("Exact luminaire count", _fmt(r.exact_luminaire_count, 3)),
            ("Luminaires required (rounded up)", str(r.luminaires_required)),
            ("Masts required by lumen method", f"{r.masts_required}  ({r.installed_luminaires} installed heads at {r.luminaires_per_mast} per mast)"),
            ("Achieved average illuminance with installed heads", f"{_fmt(r.achieved_illuminance_lx, 2)} lx"),
            (
                "Geometric grid",
                f"{grid.total_masts} masts ({grid.masts_along_length} x {grid.masts_along_width}) "
                f"at target spacing {_fmt(grid.target_spacing_m, 1)} m "
                f"(actual {_fmt(grid.actual_spacing_length_m, 1)} m by {_fmt(grid.actual_spacing_width_m, 1)} m)",
            ),
            (
                "Conservative preliminary mast count",
                f"{conservative}  (the larger of the lumen-method and grid counts; verify photometrically)",
            ),
            ("Grid note", grid.note),
        ]
    )


def run_height(width: float, arrangement: str, s_over_h: float) -> str:
    try:
        r = suggest_mounting_height(width, arrangement, s_over_h)
    except ValueError as exc:
        return f"**Error:** {exc}"
    lo, hi = r.typical_band_m
    return _lines(
        [
            ("Arrangement", r.arrangement),
            ("Suggested mounting height", f"{_fmt(r.suggested_height_m, 1)} m  (clamped to a typical band of {lo:g}–{hi:g} m)"),
            ("Planning spacing at the chosen S/H", f"{_fmt(r.suggested_spacing_m, 1)} m  (S/H = {r.spacing_to_height_used:g})"),
            ("Resulting W/H", _fmt(r.width_to_height, 2)),
            ("Comment", r.arrangement_comment),
            ("Notes", " ".join(r.notes)),
        ]
    )


def build_app() -> gr.Blocks:
    theme = gr.themes.Soft()
    with gr.Blocks(theme=theme, title="Street Lighting Calculator — SOLARTODO") as demo:
        with gr.Row():
            if LOGO.exists():
                gr.Image(str(LOGO), show_label=False, show_download_button=False, container=False, width=72)
            gr.Markdown(
                """
# Street lighting calculator
**Open-source street and area lighting design helper** — lighting class selection,
average illuminance (lux), pole spacing, layout checks, high-mast counts and
mounting-height suggestions. By [SOLARTODO LIMITED](https://www.solartodo.com).

Keywords: street lighting calculator, pole spacing, lux, illuminance, EN 13201, CIE 115.
                """
            )
        gr.Markdown(f"*{DISCLAIMER}*")

        with gr.Tabs():
            with gr.Tab("Lighting class"):
                gr.Markdown(
                    "Look up indicative M (traffic luminance), C (conflict-area illuminance) "
                    "or P (pedestrian illuminance) criteria, or ask for a *simplified* class "
                    "suggestion. " + STANDARD_NOTE
                )
                with gr.Row():
                    class_id = gr.Dropdown(CLASS_CHOICES, value="M3", label="Lighting class")
                    q0 = gr.Number(value=0.07, label="q0 for M-class lux estimate, cd/(m2.lx)")
                class_btn = gr.Button("Look up class", variant="primary")
                class_out = gr.Markdown()
                class_btn.click(run_class_lookup, [class_id, q0], class_out)

                gr.Markdown("### Simplified class suggestion")
                with gr.Row():
                    area = gr.Dropdown(AREA_CHOICES, value="traffic_route", label="Area type")
                    speed = gr.Number(value=50, label="Design speed (km/h), 0 if unknown")
                with gr.Row():
                    volume = gr.Dropdown(LEVELS, value="medium", label="Traffic volume")
                    complexity = gr.Dropdown(LEVELS, value="medium", label="Layout complexity")
                    pedestrians = gr.Dropdown(LEVELS, value="medium", label="Pedestrian activity (P classes)")
                sug_btn = gr.Button("Suggest class")
                sug_out = gr.Markdown()
                sug_btn.click(
                    run_class_suggest,
                    [area, speed, volume, complexity, pedestrians, q0],
                    sug_out,
                )

            with gr.Tab("Average illuminance"):
                gr.Markdown(
                    "Lumen method: **E_avg = (Phi × n × UF × MF) / (S × W)**. "
                    "Enter utilization factor and maintenance factor from photometric "
                    "and maintenance data; typical UF is often about 0.35–0.60 and a "
                    "starting MF for sealed outdoor LED luminaires is often about 0.70–0.85, "
                    "but you must use project values."
                )
                with gr.Row():
                    e_flux = gr.Number(value=18000, label="Luminaire flux Phi (lm)")
                    e_uf = gr.Number(value=0.48, label="Utilization factor UF")
                    e_mf = gr.Number(value=0.80, label="Maintenance factor MF")
                with gr.Row():
                    e_s = gr.Number(value=32, label="Pole spacing S (m)")
                    e_w = gr.Number(value=7, label="Road / strip width W (m)")
                    e_n = gr.Number(value=1, precision=0, label="Luminaires per span n")
                e_btn = gr.Button("Calculate E_avg", variant="primary")
                e_out = gr.Markdown()
                e_btn.click(run_illuminance, [e_flux, e_uf, e_mf, e_s, e_w, e_n], e_out)

            with gr.Tab("Pole spacing"):
                gr.Markdown(
                    "Maximum spacing from **S_max = (Phi × n × UF × MF) / (E_target × W)**, "
                    "then capped by a spacing-to-height ratio so that a large photometric "
                    "S_max does not quietly fail uniformity. Opposite and staggered layouts "
                    "use n = 2 when S is the spacing along one row."
                )
                with gr.Row():
                    s_flux = gr.Number(value=18000, label="Luminaire flux Phi (lm)")
                    s_uf = gr.Number(value=0.48, label="Utilization factor UF")
                    s_mf = gr.Number(value=0.80, label="Maintenance factor MF")
                with gr.Row():
                    s_e = gr.Number(value=15, label="Target E_avg (lx)")
                    s_w = gr.Number(value=7, label="Road width W (m)")
                    s_h = gr.Number(value=10, label="Mounting height H (m)")
                with gr.Row():
                    s_arr = gr.Dropdown(ARRANGEMENTS, value="opposite", label="Arrangement")
                    s_ratio = gr.Number(value=4.0, label="Maximum S/H cap")
                s_btn = gr.Button("Calculate spacing", variant="primary")
                s_out = gr.Markdown()
                s_btn.click(
                    run_spacing,
                    [s_flux, s_uf, s_mf, s_e, s_w, s_h, s_arr, s_ratio],
                    s_out,
                )

            with gr.Tab("Layout check"):
                gr.Markdown(
                    "Checks S/H and W/H for single-sided, staggered or opposite layouts. "
                    "A planning S/H of about 3 to 4 is common with typical street-lighting "
                    "optics; above 4 review uniformity, and above 5 the ratio is often too wide."
                )
                with gr.Row():
                    l_s = gr.Number(value=32, label="Spacing S (m)")
                    l_h = gr.Number(value=10, label="Mounting height H (m)")
                    l_w = gr.Number(value=7, label="Road width W (m)")
                    l_arr = gr.Dropdown(ARRANGEMENTS, value="single_sided", label="Arrangement")
                l_btn = gr.Button("Check layout", variant="primary")
                l_out = gr.Markdown()
                l_btn.click(run_layout, [l_s, l_h, l_w, l_arr], l_out)

            with gr.Tab("High-mast / area"):
                gr.Markdown(
                    "Luminaire count **N = (E_target × A) / (Phi × UF × MF)**, rounded up, "
                    "plus a geometric mast grid at a chosen S/H (about 2.5–3.5 is a common "
                    "high-mast planning starting point). Take the more conservative mast count."
                )
                with gr.Row():
                    h_e = gr.Number(value=20, label="Target E_avg (lx)")
                    h_len = gr.Number(value=120, label="Site length (m)")
                    h_w = gr.Number(value=80, label="Site width (m)")
                with gr.Row():
                    h_flux = gr.Number(value=90000, label="Flux per luminaire Phi (lm)")
                    h_uf = gr.Number(value=0.55, label="Utilization factor UF")
                    h_mf = gr.Number(value=0.75, label="Maintenance factor MF")
                with gr.Row():
                    h_per = gr.Number(value=6, precision=0, label="Luminaires per mast")
                    h_h = gr.Number(value=25, label="Mounting height H (m)")
                    h_ratio = gr.Number(value=3.0, label="Grid S/H")
                h_btn = gr.Button("Calculate high-mast", variant="primary")
                h_out = gr.Markdown()
                h_btn.click(
                    run_high_mast,
                    [h_e, h_len, h_w, h_flux, h_uf, h_mf, h_per, h_h, h_ratio],
                    h_out,
                )

            with gr.Tab("Mounting height"):
                gr.Markdown(
                    "Indicative mounting height versus road width, with a planning spacing "
                    "from a chosen S/H. These bands are design practice, not a standard table."
                )
                with gr.Row():
                    m_w = gr.Number(value=7, label="Road or site width (m)")
                    m_arr = gr.Dropdown(HEIGHT_ARRANGEMENTS, value="single_sided", label="Arrangement")
                    m_ratio = gr.Number(value=3.5, label="Planning S/H")
                m_btn = gr.Button("Suggest height", variant="primary")
                m_out = gr.Markdown()
                m_btn.click(run_height, [m_w, m_arr, m_ratio], m_out)

        gr.Markdown(
            """
---
### About SOLARTODO LIMITED

SOLARTODO LIMITED designs and manufactures smart street lights, solar street lights,
high-mast lighting, smart poles and Sentinel outdoor security poles for municipal,
highway and industrial projects worldwide. We publish open lighting-design tools
and datasets.

- Website: [https://www.solartodo.com](https://www.solartodo.com)
- Source code and licence (MIT): see this project's repository README
            """
        )
    return demo


demo = build_app()

if __name__ == "__main__":
    demo.launch()
