"""SVG plan view of a road-lighting pole layout (v1.5.0).

Pure geometry: poles are placed from spacing, road width and arrangement.
No photometry, no prices. Output is a dependency-free SVG string plus a pole
list. The browser build (docs/calc.js) produces identical SVG text.
"""

from __future__ import annotations

from .layout import ARRANGEMENTS, check_layout
from .validation import require_one_of, require_positive

PRELIMINARY_LABEL = (
    "Preliminary selection reference only; construction must follow "
    "project-issued construction drawings."
)
MIN_SPANS = 1
MAX_SPANS = 20
_W, _MARGIN_X = 800.0, 50.0
_ROAD_TOP = 90.0


def _f(value: float) -> str:
    return f"{value:.1f}"


def plan_poles(spacing_m: float, road_width_m: float, arrangement: str = "single_sided", spans: int = 4) -> list[dict]:
    """Pole positions in metres: x along the road from 0, side 'top' or 'bottom'."""
    s = require_positive("spacing_m", spacing_m)
    require_positive("road_width_m", road_width_m)
    arr = require_one_of("arrangement", arrangement, ARRANGEMENTS)
    n = _spans(spans)
    poles: list[dict] = []
    for i in range(n + 1):
        poles.append({"x_m": round(i * s, 3), "side": "top"})
        if arr == "opposite":
            poles.append({"x_m": round(i * s, 3), "side": "bottom"})
    if arr == "staggered":
        for i in range(n):
            poles.append({"x_m": round(i * s + s / 2, 3), "side": "bottom"})
    poles.sort(key=lambda p: (p["x_m"], p["side"] != "top"))
    return poles


def _spans(spans: int) -> int:
    if isinstance(spans, bool) or int(spans) != spans:
        raise ValueError("spans must be a whole number.")
    spans = int(spans)
    if spans < MIN_SPANS or spans > MAX_SPANS:
        raise ValueError(f"spans must be between {MIN_SPANS} and {MAX_SPANS}.")
    return spans


def layout_plan_svg(
    spacing_m: float,
    mounting_height_m: float,
    road_width_m: float,
    arrangement: str = "single_sided",
    spans: int = 4,
) -> dict[str, object]:
    """Return {'svg': str, 'poles': [...], 'layout': {...}} for a plan view."""
    chk = check_layout(spacing_m, mounting_height_m, road_width_m, arrangement)
    n = _spans(spans)
    s, w = chk.spacing_m, chk.road_width_m
    poles = plan_poles(s, w, chk.arrangement, n)
    length = n * s
    k = min((_W - 2 * _MARGIN_X) / length, 140.0 / w)
    road_h = w * k
    x0 = _MARGIN_X
    y0 = _ROAD_TOP
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 %s" role="img" '
        'aria-label="Plan view of %s pole layout">' % (_f(y0 + road_h + 120), chk.arrangement.replace("_", "-")),
        '<title>Pole layout plan: %s, S = %s m, W = %s m</title>' % (chk.arrangement.replace("_", "-"), _f(s), _f(w)),
        '<rect x="0" y="0" width="800" height="%s" fill="#ffffff"/>' % _f(y0 + road_h + 120),
        '<rect x="%s" y="%s" width="%s" height="%s" fill="#d9dde3" stroke="#555" stroke-width="1"/>'
        % (_f(x0), _f(y0), _f(length * k), _f(road_h)),
        '<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#ffffff" stroke-width="2" stroke-dasharray="10 8"/>'
        % (_f(x0), _f(y0 + road_h / 2), _f(x0 + length * k), _f(y0 + road_h / 2)),
    ]
    for p in poles:
        cx = x0 + p["x_m"] * k
        cy = y0 - 12 if p["side"] == "top" else y0 + road_h + 12
        out.append('<circle cx="%s" cy="%s" r="6" fill="#0b5ed7" stroke="#08306b" stroke-width="1.5"/>' % (_f(cx), _f(cy)))
    dy = y0 + road_h + 40
    out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#222" stroke-width="1"/>' % (_f(x0), _f(dy), _f(x0 + s * k), _f(dy)))
    out.append('<text x="%s" y="%s" font-size="14" text-anchor="middle" font-family="sans-serif">S = %s m</text>' % (_f(x0 + s * k / 2), _f(dy + 18), _f(s)))
    out.append('<text x="%s" y="%s" font-size="14" font-family="sans-serif">W = %s m, H = %s m, S/H = %s</text>' % (_f(x0), _f(y0 - 40), _f(w), _f(chk.mounting_height_m), f"{chk.spacing_to_height:.2f}"))
    out.append('<text x="%s" y="%s" font-size="13" font-family="sans-serif">%s, %d poles shown. SOLARTODO LIMITED - solartodo.com</text>' % (_f(x0), _f(dy + 44), chk.arrangement.replace("_", "-"), len(poles)))
    out.append('<text x="%s" y="%s" font-size="11" font-family="sans-serif">%s</text>' % (_f(x0), _f(dy + 64), PRELIMINARY_LABEL))
    out.append("</svg>")
    return {
        "arrangement": chk.arrangement,
        "spans": n,
        "scale_px_per_m": round(k, 4),
        "pole_count": len(poles),
        "poles": poles,
        "layout": chk.as_dict(),
        "svg": "\n".join(out),
        "preliminary_note": PRELIMINARY_LABEL,
    }
