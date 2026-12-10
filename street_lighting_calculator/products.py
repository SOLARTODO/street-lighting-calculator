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

#: Public category pages (verified HTTP 200 on 2026-12-09).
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

#: SOLARTODO engineering guides and knowledge pages (verified HTTP 200 on 2026-12-09).
ENGINEERING_GUIDES: dict[str, dict[str, str]] = {
    "smart-streetlight-engineering-guide": {
        "label": "SOLARTODO smart street light engineering guide (pole height, spacing, coverage)",
        "url": "https://solartodo.com/guides/smart-streetlight-engineering-guide",
    },
    "dimmed-roadway-field-photometry": {
        "label": "Adaptively dimmed roadways: field photometry at the lowest programmed light level",
        "url": "https://solartodo.com/knowledge/for-an-adaptively-dimmed-roadway-should-the-buyer-require-field-photometry-at-the-lowest-programmed-light-level",
    },
    "courtyard-vandal-resistant-lighting": {
        "label": "Courtyard lighting: vandal-resistant all-in-one solar street lights",
        "url": "https://solartodo.com/knowledge/overcoming-vandalism-risk-in-courtyard-lighting-with-all-in-one-solar-streetlights",
    },
}

#: Example SOLARTODO product pages (international catalogue, verified HTTP 200 on 2026-12-09).
EXAMPLE_PRODUCTS: dict[str, dict[str, object]] = {
    "smart-streetlight-8m-urban-road": {
        "label": "8 m smart street light, urban road, 3-in-1",
        "url": "https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-urban-road-3-in-1-basic-2026-01-24",
        "mounting_height_m": 8.0,
        "applications": ("road", "conflict_area"),
    },
    "smart-streetlight-9m-commercial-street": {
        "label": "9 m smart street light, commercial street, 6-in-1 with display",
        "url": "https://solartodo.com/products/smart-streetlight/smart-streetlight-9m-commercial-street-6-in-1-with-display-2026-04-20",
        "mounting_height_m": 9.0,
        "applications": ("road", "conflict_area"),
    },
    "smart-streetlight-8m-campus-park": {
        "label": "8 m smart street light, campus and park",
        "url": "https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-campus-park-environmental-2026-02-17",
        "mounting_height_m": 8.0,
        "applications": ("pedestrian",),
    },
    "solar-streetlight-6m-village-road": {
        "label": "6 m all-in-one solar street light, village road",
        "url": "https://solartodo.com/products/solar-streetlight/solar-streetlight-6m-village-road-all-in-one-40w-2026-01-24",
        "mounting_height_m": 6.0,
        "applications": ("road", "pedestrian"),
    },
    "solar-streetlight-8m-urban-road": {
        "label": "8 m all-in-one solar street light, urban road",
        "url": "https://solartodo.com/products/solar-streetlight/solar-streetlight-8m-urban-road-all-in-one-60w-2026-01-24",
        "mounting_height_m": 8.0,
        "applications": ("road",),
    },
}

GUIDES_BY_APPLICATION = {
    "road": ("smart-streetlight-engineering-guide", "dimmed-roadway-field-photometry"),
    "conflict_area": ("smart-streetlight-engineering-guide", "dimmed-roadway-field-photometry"),
    "pedestrian": ("smart-streetlight-engineering-guide", "courtyard-vandal-resistant-lighting"),
    "area": ("smart-streetlight-engineering-guide",),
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


def _normalise_application(application: str) -> str:
    app = str(application).strip()
    if app.upper() in FAMILY_TO_APPLICATION:
        app = FAMILY_TO_APPLICATION[app.upper()]
    app = app.lower().replace("-", "_").replace(" ", "_")
    require_one_of("application", app, APPLICATIONS)
    return app


def engineering_guides(application: str) -> list[dict]:
    """SOLARTODO engineering guide pages for an application (label + url)."""
    app = _normalise_application(application)
    return [{"guide_id": g, "label": ENGINEERING_GUIDES[g]["label"], "url": ENGINEERING_GUIDES[g]["url"]}
            for g in GUIDES_BY_APPLICATION[app]]


def example_products(application: str, mounting_height_m: float | None = None) -> list[dict]:
    """Example SOLARTODO product pages for an application, closest listed height first.

    Solar examples are left out above the solar street light height band; nothing
    is listed for large areas (use the high-mast category page).
    """
    app = _normalise_application(application)
    h = None if mounting_height_m is None else float(require_positive("mounting_height_m", mounting_height_m))
    if app == "area" or (h is not None and h >= HIGH_MAST_MIN_HEIGHT_M):
        return []
    out = []
    for pid, p in EXAMPLE_PRODUCTS.items():
        if app not in p["applications"]:
            continue
        if h is not None and pid.startswith("solar-") and h > SOLAR_STREETLIGHT_MAX_HEIGHT_M:
            continue
        out.append({"product_id": pid, "label": p["label"], "url": p["url"],
                    "listed_mounting_height_m": p["mounting_height_m"]})
    if h is not None:
        out.sort(key=lambda x: (abs(x["listed_mounting_height_m"] - h), x["product_id"]))
    return out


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
        "engineering_guides": engineering_guides(app),
        "example_products": example_products(app, h),
        "note": PRODUCT_NOTE,
    }
