"""Lighting class lookup and a simplified selection helper.

The photometric figures below are *indicative values commonly associated
with EN 13201-2 and, in spirit, with CIE 115*. They are provided so that
preliminary studies and teaching examples have a transparent starting
point. They are **not** a substitute for the official standard tables.

Always confirm:

- the formal class-selection procedure in EN 13201-1 / CIE 115
- the maintained photometric criteria in the current edition of EN 13201-2
  (and any applicable national annex)

before using a class in a real project. This module does not implement
glare (threshold increment fTI), edge illuminance ratio, surround ratio,
or hemispherical / semicylindrical / vertical illuminance classes.
"""

from __future__ import annotations

from dataclasses import dataclass

from .validation import require_one_of, require_positive

STANDARD_NOTE = (
    "Indicative values commonly associated with EN 13201-2 and CIE 115, "
    "for preliminary and educational use only. Confirm against the current "
    "official standard before project use."
)

DEFAULT_Q0 = 0.07
# Typical published average luminance coefficient q0 for a CIE C2 / R3
# (darkish asphaltic) road surface, in cd/(m2.lx). Concrete and lighter
# surfaces have a higher q0 (often around 0.10). The conversion
# E_approx = L_avg / q0 is a rough average only; it is not an r-table
# luminance calculation.


@dataclass(frozen=True)
class LightingClassCriteria:
    """Indicative maintained criteria for one lighting class."""

    class_id: str
    family: str
    description: str
    quantity: str
    average_luminance_cd_m2: float | None
    average_illuminance_lx: float | None
    overall_uniformity_uo: float | None
    longitudinal_uniformity_ul: float | None
    minimum_illuminance_lx: float | None
    approximate_illuminance_lx: float | None
    source_note: str = STANDARD_NOTE

    def as_dict(self) -> dict[str, object]:
        return {
            "class_id": self.class_id,
            "family": self.family,
            "description": self.description,
            "quantity": self.quantity,
            "average_luminance_cd_m2": self.average_luminance_cd_m2,
            "average_illuminance_lx": self.average_illuminance_lx,
            "overall_uniformity_uo": self.overall_uniformity_uo,
            "longitudinal_uniformity_ul": self.longitudinal_uniformity_ul,
            "minimum_illuminance_lx": self.minimum_illuminance_lx,
            "approximate_illuminance_lx": self.approximate_illuminance_lx,
            "source_note": self.source_note,
        }


def _m_class(
    class_id: str,
    description: str,
    lav: float,
    uo: float,
    ul: float,
    q0: float = DEFAULT_Q0,
) -> LightingClassCriteria:
    return LightingClassCriteria(
        class_id=class_id,
        family="M",
        description=description,
        quantity="luminance",
        average_luminance_cd_m2=lav,
        average_illuminance_lx=None,
        overall_uniformity_uo=uo,
        longitudinal_uniformity_ul=ul,
        minimum_illuminance_lx=None,
        approximate_illuminance_lx=round(lav / q0, 2),
    )


def _c_class(class_id: str, description: str, e_avg: float, uo: float) -> LightingClassCriteria:
    return LightingClassCriteria(
        class_id=class_id,
        family="C",
        description=description,
        quantity="illuminance",
        average_luminance_cd_m2=None,
        average_illuminance_lx=e_avg,
        overall_uniformity_uo=uo,
        longitudinal_uniformity_ul=None,
        minimum_illuminance_lx=round(e_avg * uo, 2),
        approximate_illuminance_lx=e_avg,
    )


def _p_class(class_id: str, description: str, e_avg: float, e_min: float) -> LightingClassCriteria:
    uo = round(e_min / e_avg, 3) if e_avg else None
    return LightingClassCriteria(
        class_id=class_id,
        family="P",
        description=description,
        quantity="illuminance",
        average_luminance_cd_m2=None,
        average_illuminance_lx=e_avg,
        overall_uniformity_uo=uo,
        longitudinal_uniformity_ul=None,
        minimum_illuminance_lx=e_min,
        approximate_illuminance_lx=e_avg,
    )


# Indicative table. L, Uo and Ul for M classes, E and Uo for C classes,
# and E / Emin for P classes follow figures widely reproduced from
# EN 13201-2:2015. Approximate lux for M classes uses q0 = 0.07.
LIGHTING_CLASSES: dict[str, LightingClassCriteria] = {
    "M1": _m_class("M1", "Highest motor-traffic class; high-speed, high-volume or complex routes", 2.00, 0.40, 0.70),
    "M2": _m_class("M2", "Major highways and dual carriageways with high traffic importance", 1.50, 0.40, 0.70),
    "M3": _m_class("M3", "Urban arterials and important collectors", 1.00, 0.40, 0.60),
    "M4": _m_class("M4", "Typical urban roads of moderate importance", 0.75, 0.40, 0.60),
    "M5": _m_class("M5", "Local roads with modest traffic", 0.50, 0.35, 0.40),
    "M6": _m_class("M6", "Low-speed, low-volume access roads", 0.30, 0.35, 0.40),
    "C0": _c_class("C0", "Highest conflict-area class (complex, high-speed junctions)", 50.0, 0.40),
    "C1": _c_class("C1", "Major conflict areas and busy junctions", 30.0, 0.40),
    "C2": _c_class("C2", "Urban conflict areas, typical junctions and crossings", 20.0, 0.40),
    "C3": _c_class("C3", "Moderate conflict areas", 15.0, 0.40),
    "C4": _c_class("C4", "Minor conflict areas", 10.0, 0.40),
    "C5": _c_class("C5", "Low-importance conflict areas", 7.5, 0.40),
    "P1": _p_class("P1", "High pedestrian / cycle activity, commercial or busy public areas", 15.0, 3.0),
    "P2": _p_class("P2", "Busy pedestrian or mixed-use public areas", 10.0, 2.0),
    "P3": _p_class("P3", "Typical residential streets and well-used footways", 7.5, 1.5),
    "P4": _p_class("P4", "Ordinary residential streets and footways", 5.0, 1.0),
    "P5": _p_class("P5", "Low-use residential access and footways", 3.0, 0.6),
    "P6": _p_class("P6", "Very low-use pedestrian areas", 2.0, 0.4),
}


@dataclass(frozen=True)
class ClassSuggestion:
    suggested_class: str
    family: str
    rationale: str
    criteria: LightingClassCriteria
    alternatives: tuple[str, ...]
    caveats: str

    def as_dict(self) -> dict[str, object]:
        return {
            "suggested_class": self.suggested_class,
            "family": self.family,
            "rationale": self.rationale,
            "criteria": self.criteria.as_dict(),
            "alternatives": list(self.alternatives),
            "caveats": self.caveats,
        }


AREA_TRAFFIC = "traffic_route"
AREA_CONFLICT = "conflict_area"
AREA_PEDESTRIAN = "pedestrian_or_residential"
AREA_TYPES = (AREA_TRAFFIC, AREA_CONFLICT, AREA_PEDESTRIAN)
VOLUME_LEVELS = ("low", "medium", "high")
COMPLEXITY_LEVELS = ("low", "medium", "high")
PEDESTRIAN_LEVELS = ("low", "medium", "high")

_CAVEATS = (
    "This suggestion is a simplified, opinionated helper in the style of "
    "EN 13201-1 / CIE 115 class families. It is not the official decision "
    "table (which also considers traffic composition, navigational task, "
    "parked vehicles, ambient luminosity, facial recognition and other "
    "parameters). Verify the class, and every photometric figure, against "
    "the current standards and the project brief."
)


def list_classes(family: str | None = None) -> list[LightingClassCriteria]:
    """Return all classes, or only those in family 'M', 'C' or 'P'."""
    if family is None:
        return [LIGHTING_CLASSES[k] for k in LIGHTING_CLASSES]
    key = family.strip().upper()
    if key not in {"M", "C", "P"}:
        raise ValueError("family must be 'M', 'C', 'P', or None.")
    return [c for c in LIGHTING_CLASSES.values() if c.family == key]


def get_lighting_class(class_id: str, *, q0: float = DEFAULT_Q0) -> LightingClassCriteria:
    """Look up indicative criteria for a class such as 'M3', 'C2' or 'P4'."""
    key = class_id.strip().upper()
    if key not in LIGHTING_CLASSES:
        known = ", ".join(LIGHTING_CLASSES)
        raise ValueError(f"Unknown lighting class {class_id!r}. Known classes: {known}.")
    criteria = LIGHTING_CLASSES[key]
    if criteria.family == "M" and q0 != DEFAULT_Q0:
        require_positive("q0", q0)
        return LightingClassCriteria(
            class_id=criteria.class_id,
            family=criteria.family,
            description=criteria.description,
            quantity=criteria.quantity,
            average_luminance_cd_m2=criteria.average_luminance_cd_m2,
            average_illuminance_lx=None,
            overall_uniformity_uo=criteria.overall_uniformity_uo,
            longitudinal_uniformity_ul=criteria.longitudinal_uniformity_ul,
            minimum_illuminance_lx=None,
            approximate_illuminance_lx=round(
                (criteria.average_luminance_cd_m2 or 0.0) / q0, 2
            ),
            source_note=(
                criteria.source_note
                + f" Approximate illuminance uses the supplied q0 = {q0} cd/(m2.lx)."
            ),
        )
    return criteria


def luminance_to_approx_illuminance(luminance_cd_m2: float, q0: float = DEFAULT_Q0) -> float:
    """Approximate average illuminance from average luminance: E = L / q0."""
    require_positive("luminance_cd_m2", luminance_cd_m2)
    require_positive("q0", q0)
    return luminance_cd_m2 / q0


def _neighbours(class_id: str) -> tuple[str, ...]:
    family, idx = class_id[0], int(class_id[1:])
    out: list[str] = []
    lo, hi = (0, 5) if family == "C" else (1, 6)
    if idx - 1 >= lo:
        out.append(f"{family}{idx - 1}")
    if idx + 1 <= hi:
        out.append(f"{family}{idx + 1}")
    return tuple(out)


def _clamp_index(value: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, value))


def suggest_lighting_class(
    area_type: str,
    design_speed_kmh: float | None = None,
    traffic_volume: str = "medium",
    complexity: str = "medium",
    pedestrian_activity: str = "medium",
    q0: float = DEFAULT_Q0,
) -> ClassSuggestion:
    """Suggest an indicative M, C or P class from a few planning inputs.

    This is a transparent, simplified rule set — not the official
    EN 13201-1 / CIE 115 selection procedure.
    """
    area = require_one_of("area_type", area_type, AREA_TYPES)
    volume = require_one_of("traffic_volume", traffic_volume, VOLUME_LEVELS)
    complex_ = require_one_of("complexity", complexity, COMPLEXITY_LEVELS)
    pedestrians = require_one_of(
        "pedestrian_activity", pedestrian_activity, PEDESTRIAN_LEVELS
    )
    if design_speed_kmh is not None:
        require_positive("design_speed_kmh", design_speed_kmh)

    if area == AREA_TRAFFIC:
        class_id, rationale = _suggest_m(design_speed_kmh, volume, complex_)
    elif area == AREA_CONFLICT:
        class_id, rationale = _suggest_c(design_speed_kmh, volume, complex_)
    else:
        class_id, rationale = _suggest_p(pedestrians, volume, complex_)

    criteria = get_lighting_class(class_id, q0=q0)
    return ClassSuggestion(
        suggested_class=class_id,
        family=criteria.family,
        rationale=rationale,
        criteria=criteria,
        alternatives=_neighbours(class_id),
        caveats=_CAVEATS,
    )


def _suggest_m(
    speed: float | None, volume: str, complexity: str
) -> tuple[str, str]:
    if speed is None:
        base = 4
        speed_bit = "No design speed was given, so the helper starts from a typical urban M4."
    elif speed >= 100:
        base = 2
        speed_bit = f"Design speed {speed:g} km/h is treated as high-speed (starting from M2)."
    elif speed >= 80:
        base = 3
        speed_bit = f"Design speed {speed:g} km/h is treated as a major inter-urban route (starting from M3)."
    elif speed >= 60:
        base = 3
        speed_bit = f"Design speed {speed:g} km/h is treated as a higher-speed urban / inter-urban road (starting from M3)."
    elif speed >= 50:
        base = 4
        speed_bit = f"Design speed {speed:g} km/h is treated as a typical urban road (starting from M4)."
    elif speed >= 30:
        base = 5
        speed_bit = f"Design speed {speed:g} km/h is treated as a local road (starting from M5)."
    else:
        base = 6
        speed_bit = f"Design speed {speed:g} km/h is treated as a low-speed access road (starting from M6)."

    shift = 0
    parts = [speed_bit]
    if volume == "high":
        shift -= 1
        parts.append("High traffic volume tightens the class by one step.")
    elif volume == "low":
        shift += 1
        parts.append("Low traffic volume relaxes the class by one step.")
    if complexity == "high":
        shift -= 1
        parts.append("High layout complexity (junctions, conflict, navigational demand) tightens the class by one step.")
    idx = _clamp_index(base + shift, 1, 6)
    return f"M{idx}", " ".join(parts)


def _suggest_c(
    speed: float | None, volume: str, complexity: str
) -> tuple[str, str]:
    score = 3  # start near C3
    bits: list[str] = ["Conflict-area helper starts from a moderate C3."]
    if speed is not None:
        if speed >= 90:
            score -= 2
            bits.append(f"Design speed {speed:g} km/h is high, so the class is tightened by two steps.")
        elif speed >= 60:
            score -= 1
            bits.append(f"Design speed {speed:g} km/h tightens the class by one step.")
        elif speed < 30:
            score += 1
            bits.append(f"Design speed {speed:g} km/h relaxes the class by one step.")
        else:
            bits.append(f"Design speed {speed:g} km/h is in a typical urban band.")
    if volume == "high":
        score -= 1
        bits.append("High traffic volume tightens the class by one step.")
    elif volume == "low":
        score += 1
        bits.append("Low traffic volume relaxes the class by one step.")
    if complexity == "high":
        score -= 1
        bits.append("High junction complexity tightens the class by one step.")
    elif complexity == "low":
        score += 1
        bits.append("Low junction complexity relaxes the class by one step.")
    idx = _clamp_index(score, 0, 5)
    return f"C{idx}", " ".join(bits)


def _suggest_p(
    pedestrians: str, volume: str, complexity: str
) -> tuple[str, str]:
    if pedestrians == "high":
        base = 2
        bits = ["High pedestrian activity starts from P2."]
    elif pedestrians == "medium":
        base = 4
        bits = ["Medium pedestrian activity starts from P4."]
    else:
        base = 5
        bits = ["Low pedestrian activity starts from P5."]
    shift = 0
    if volume == "high" or complexity == "high":
        shift -= 1
        bits.append("High adjacent traffic or complexity tightens the class by one step.")
    if volume == "low" and complexity == "low" and pedestrians != "high":
        shift += 1
        bits.append("Low traffic and low complexity relax the class by one step.")
    idx = _clamp_index(base + shift, 1, 6)
    return f"P{idx}", " ".join(bits)
