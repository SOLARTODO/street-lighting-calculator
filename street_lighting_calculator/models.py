"""Model library: LANGLIDE street, area and pedestrian lighting models.

Data come from the public LANGLIDE machine-readable catalog
(https://langlide.com/ai/catalog.json), rebuilt with ``tools/build_models.py``.
Only technical fields are kept: no prices and no solar-panel or battery data.
Download links (CAD DXF, DIALux / Relux IES photometry, IFC4 BIM) are listed
only when they answered HTTP 200 at build time.

Preliminary selection reference only; construction must follow
project-issued construction drawings.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .validation import require_one_of, require_positive

PRELIMINARY_LABEL = (
    "Preliminary selection reference only; construction must follow "
    "project-issued construction drawings."
)
APPLICATIONS = ("road", "conflict_area", "pedestrian", "area")
_FAMILY = {"M": "road", "C": "conflict_area", "P": "pedestrian"}

HIGH_MAST_MIN_HEIGHT_M = 15.0
COURTYARD_MAX_HEIGHT_M = 5.0

_DATA = Path(__file__).with_name("data") / "models.json"


@lru_cache(maxsize=1)
def load_model_library() -> dict:
    """Return the full library document (metadata plus ``models`` list)."""
    return json.loads(_DATA.read_text(encoding="utf-8"))


def list_models(application: str | None = None) -> list[dict]:
    """All models, or those for one application (road, pedestrian, area)."""
    models = load_model_library()["models"]
    if application is None:
        return [dict(m) for m in models]
    app = _normalise(application)
    return [dict(m) for m in models if m["application"] == _app_for_models(app)]


def _normalise(application: str) -> str:
    app = str(application).strip()
    if app.upper() in _FAMILY:
        app = _FAMILY[app.upper()]
    return require_one_of("application", app, APPLICATIONS)


def _app_for_models(app: str) -> str:
    # Conflict areas (junctions, crossings) are lit with road luminaires.
    return "road" if app == "conflict_area" else app


def _by_height_rule(app: str, h: float) -> list[dict]:
    """Same height rules as products.suggest_product_categories."""
    if app == "area" or h >= HIGH_MAST_MIN_HEIGHT_M:
        return list_models("area")
    if app == "pedestrian" and h <= COURTYARD_MAX_HEIGHT_M:
        return list_models("pedestrian")
    return list_models("road")


def suggest_models(application: str, mounting_height_m: float | None = None) -> dict:
    """Library models for an application, closest mounting height first.

    ``application`` is road, conflict_area, pedestrian or area (or a class
    family letter M / C / P). With ``mounting_height_m`` the list is sorted
    by distance between that height and each model's listed height.
    """
    app = _normalise(application)
    h = None
    if mounting_height_m is not None:
        h = float(require_positive("mounting_height_m", mounting_height_m))
    models = list_models(app) if h is None else _by_height_rule(app, h)
    if h is not None:
        models.sort(key=lambda m: (abs((m["mounting_height_m"] or h) - h), m["code"]))
    lib = load_model_library()
    return {
        "application": app,
        "mounting_height_m": h,
        "models": models,
        "source": lib["source"],
        "source_generation": lib["source_generation"],
        "license": lib["license"],
        "note": PRELIMINARY_LABEL,
    }
