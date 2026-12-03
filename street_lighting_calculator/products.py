"""Match a preliminary lighting layout to SOLARTODO product categories.

This is a navigation helper, not a selection or sizing tool. It maps the
application (road, conflict area, pedestrian path, large area) and the
mounting height you are working with onto the public SOLARTODO product
category pages where matching luminaires and poles are listed. It does not
size solar panels or batteries, does not choose a model, and quotes no prices.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .validation import require_one_of, require_positive

#: Public category pages (verified HTTP 200 on 2026-12-03).
PRODUCT_CATEGORIES: dict[str, dict[str, str]] = {
    "smart-streetlight": {
        "label": "Smart street lights and smart poles",
        "url": "https://solartodo.com/products/smart-streetlight",
    },
    "solar-streetlight": {
        "label": "Solar street lights (luminaire and pole)",
        "url": "https://solartodo.com/products/solar-streetlight",
    },
    "led-street-light-head": {
        "label": "LED street light heads (engineering line)",
        "url": "https://mall.solartodo.com/c/led-street-light-head",
    },
    "sectional-tapered-pole": {
        "label": "Sectional tapered and straight lighting poles",
        "url": "https://mall.solartodo.com/c/sectional-tapered-pole",
    },
    "smart-pole-configurator": {
        "label": "Configurable smart street light poles (camera, Wi-Fi, display, sensors)",
        "url": "https://mall.solartodo.com/c/smart-street-light",
    },
    "high-mast-pole": {
        "label": "Auto-raising high-mast pole, 15-30 m (POLE-R51)",
        "url": "https://mall.solartodo.com/p/pole-high-mast",
    },
    "courtyard-light": {
        "label": "Courtyard and garden lights (engineering line)",
        "url": "https://mall.solartodo.com/c/solar-courtyard-light",
    },
}

APPLICATIONS = ("road", "conflict_area", "pedestrian", "area")

#: Lighting-class family -> application used by the matcher.
FAMILY_TO_APPLICATION = {"M": "road", "C": "conflict_area", "P": "pedestrian"}

HIGH_MAST_MIN_HEIGHT_M = 15.0
COURTYARD_MAX_HEIGHT_M = 5.0
SOLAR_STREETLIGHT_MAX_HEIGHT_M = 12.0

PRODUCT_NOTE = (
    "Category links for orientation only. Pick the luminaire from its "
    "photometric data and confirm the layout with a point-by-point "
    "calculation. No prices, no PV or battery sizing."
)


@dataclass(frozen=True)
class ProductCategoryMatch:
    category_id: str
    label: str
    url: str
    reason: str

    def as_dict(self) -> dict:
        return asdict(self)


def _match(cid: str, reason: str) -> ProductCategoryMatch:
    c = PRODUCT_CATEGORIES[cid]
    return ProductCategoryMatch(cid, c["label"], c["url"], reason)


def suggest_product_categories(
    application: str,
    mounting_height_m: float | None = None,
) -> dict:
    """Return the SOLARTODO category pages that fit an application and height.

    ``application`` is one of ``road``, ``conflict_area``, ``pedestrian`` or
    ``area`` (a lighting-class family letter M / C / P is also accepted).
    ``mounting_height_m`` is optional; when given it refines the match
    (for example >= 15 m points to high-mast poles).
    """
    app = str(application).strip()
    if app.upper() in FAMILY_TO_APPLICATION:
        app = FAMILY_TO_APPLICATION[app.upper()]
    app = app.lower().replace("-", "_").replace(" ", "_")
    require_one_of("application", app, APPLICATIONS)
    h = None
    if mounting_height_m is not None:
        h = float(require_positive("mounting_height_m", mounting_height_m))

    out: list[ProductCategoryMatch] = []
    if app == "area" or (h is not None and h >= HIGH_MAST_MIN_HEIGHT_M):
        out.append(_match(
            "high-mast-pole",
            "Large areas and mounting heights from about 15 m are usually lit from high masts.",
        ))
        out.append(_match(
            "smart-streetlight",
            "The smart-pole range includes 15 m sports-venue high-mast smart poles.",
        ))
        if app != "area":
            out.append(_match(
                "led-street-light-head",
                "Engineering LED heads for the road sections around the high-mast area.",
            ))
    elif app == "pedestrian" and (h is None or h <= COURTYARD_MAX_HEIGHT_M):
        out.append(_match(
            "courtyard-light",
            "Pedestrian (P-class) paths, parks and courtyards at low mounting heights.",
        ))
        out.append(_match(
            "solar-streetlight",
            "Includes courtyard, pathway and garden luminaires on short poles.",
        ))
    else:
        out.append(_match(
            "led-street-light-head",
            "Engineering LED street light heads for poles in the 6-14 m range.",
        ))
        out.append(_match(
            "sectional-tapered-pole",
            "Tapered or straight poles matching the chosen mounting height.",
        ))
        out.append(_match(
            "smart-streetlight",
            "Street lights that also carry cameras, Wi-Fi, displays or sensors.",
        ))
        if app == "conflict_area":
            out.append(_match(
                "smart-pole-configurator",
                "Junctions and crossings often add cameras or speakers on the same pole.",
            ))
        if h is None or h <= SOLAR_STREETLIGHT_MAX_HEIGHT_M:
            out.append(_match(
                "solar-streetlight",
                "Stand-alone street lighting where grid cabling is not wanted.",
            ))
    return {
        "application": app,
        "mounting_height_m": h,
        "matches": [m.as_dict() for m in out],
        "note": PRODUCT_NOTE,
    }
