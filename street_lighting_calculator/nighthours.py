"""Dusk-to-dawn operating hours by latitude and month (v2.3.0).

Estimates how many hours per night a street or pathway lighting scheme
switches on if it runs from dusk to dawn, so the figure can be fed into the
dimming-profile energy estimate (``dimming_energy`` / ``dimming_preset``).

Method (astronomical clock, no weather, no terrain, no local time zone)
-----------------------------------------------------------------------
solar declination        delta = 23.44 deg * sin(360 deg * (284 + N) / 365)   N = day of year (15th of the month)
hour angle at threshold  cos(w0) = (sin(h0) - sin(phi) sin(delta)) / (cos(phi) cos(delta))
day length               D = 2 * w0 / 15 deg per hour
night length (dusk-dawn) T = 24 - D
annual average per night = sum(T_month * days_month) / 365

``h0`` is the sun elevation at which the lights switch: ``sunset`` (-0.833 deg,
sunset / sunrise), ``civil`` (-6 deg) or ``nautical`` (-12 deg). If cos(w0) > 1
the sun never reaches the threshold (polar night, T = 24 h); if cos(w0) < -1
it never goes below it (midnight sun, T = 0 h).

Lighting only: no PV generation, battery or autonomy sizing, no prices.

Preliminary selection reference only; construction must follow
project-issued construction drawings.
"""

from __future__ import annotations

import math

from .labels import PRELIMINARY_LABEL
from .products import PRODUCT_CATEGORIES, engineering_guides

THRESHOLDS = {"sunset": -0.833, "civil": -6.0, "nautical": -12.0}
THRESHOLD_LABELS = {
    "sunset": "Sunset / sunrise (sun centre 0.833 deg below the horizon)",
    "civil": "Civil twilight (sun 6 deg below the horizon)",
    "nautical": "Nautical twilight (sun 12 deg below the horizon)",
}
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
NIGHT_HOURS_CATEGORY_IDS = ("smart-streetlight", "led-street-light-head")
NIGHT_HOURS_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights with dimming control for roads and pathways.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways.",
}
METHOD_NOTE = (
    "Astronomical estimate for the 15th of each month: no weather, terrain, buildings or time-zone offsets. "
    "Real switching follows the photocell or controller set-point."
)


def _night_length(lat_deg: float, month_index: int, h0_deg: float) -> float:
    n = sum(MONTH_DAYS[:month_index]) + 15
    delta = math.radians(23.44) * math.sin(2.0 * math.pi * (284 + n) / 365.0)
    phi = math.radians(lat_deg)
    c = (math.sin(math.radians(h0_deg)) - math.sin(phi) * math.sin(delta)) / (math.cos(phi) * math.cos(delta))
    if c >= 1.0:
        return 24.0
    if c <= -1.0:
        return 0.0
    day = 2.0 * math.degrees(math.acos(c)) / 15.0
    return 24.0 - day


def night_hours(latitude_deg: float, threshold: str = "sunset", month: int | None = None) -> dict:
    """Dusk-to-dawn hours per night for each month at ``latitude_deg`` (-66 to 66; north positive).

    ``month`` (1-12) optionally marks one month as the selected one.
    """
    try:
        lat = float(latitude_deg)
    except (TypeError, ValueError):
        raise ValueError(f"latitude_deg must be a number, got {latitude_deg!r}.") from None
    if not math.isfinite(lat) or abs(lat) > 66.0:
        raise ValueError(f"latitude_deg must be between -66 and 66 (polar regions are not covered), got {latitude_deg!r}.")
    key = str(threshold).strip().lower().replace(" ", "_").replace("-", "_")
    if key not in THRESHOLDS:
        raise ValueError(f"threshold must be one of: {', '.join(THRESHOLDS)}. Got {threshold!r}.")
    if month is not None:
        if isinstance(month, bool) or int(month) != month or not 1 <= int(month) <= 12:
            raise ValueError(f"month must be a whole number from 1 to 12, got {month!r}.")
        month = int(month)
    h0 = THRESHOLDS[key]
    months = []
    total = 0.0
    for i, name in enumerate(MONTH_NAMES):
        t = _night_length(lat, i, h0)
        total += t * MONTH_DAYS[i]
        months.append({"month": i + 1, "name": name, "days": MONTH_DAYS[i], "night_hours": round(t, 3)})
    mean = total / 365.0
    longest = max(months, key=lambda m: m["night_hours"])
    shortest = min(months, key=lambda m: m["night_hours"])
    selected = months[month - 1] if month else None
    return {
        "mode": "night_hours",
        "latitude_deg": lat,
        "threshold": key,
        "threshold_label": THRESHOLD_LABELS[key],
        "sun_elevation_deg": h0,
        "months": months,
        "annual_mean_night_hours": round(mean, 3),
        "annual_night_hours_total": round(total, 1),
        "longest_month": {"name": longest["name"], "night_hours": longest["night_hours"]},
        "shortest_month": {"name": shortest["name"], "night_hours": shortest["night_hours"]},
        "selected_month": selected,
        "suggested_dimming_night_hours": round(selected["night_hours"] if selected else mean, 2),
        "matching_product_categories": [
            {
                "category_id": cid,
                "label": PRODUCT_CATEGORIES[cid]["label"],
                "url": PRODUCT_CATEGORIES[cid]["url"],
                "reason": NIGHT_HOURS_CATEGORY_REASONS[cid],
            }
            for cid in NIGHT_HOURS_CATEGORY_IDS
        ],
        "engineering_guides": engineering_guides("road"),
        "formulas": {
            "declination": "delta = 23.44 deg * sin(360 deg * (284 + N) / 365)",
            "hour_angle": "cos(w0) = (sin(h0) - sin(phi) sin(delta)) / (cos(phi) cos(delta))",
            "night": "T = 24 - 2 * w0 / 15 deg per hour",
        },
        "notes": [
            METHOD_NOTE,
            "Use the annual mean or one month as 'operating hours per night' in the dimming estimate.",
            "Lighting only: no PV generation, battery or autonomy sizing, no prices.",
        ],
        "preliminary_note": PRELIMINARY_LABEL,
    }
