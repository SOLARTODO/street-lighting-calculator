"""High-mast and area-lighting helpers.

Number of luminaires for a rectangular (or otherwise known) area from
the lumen method:

    N = (E_target * A) / (Phi * UF * MF)

The count is rounded up. Mast count is ceil(N / luminaires_per_mast).

A second, geometric check places masts on a grid whose spacing is a
chosen multiple of mounting height (a common planning starting point
is about 2.5 to 3.5 times the mounting height for area lighting). The
designer should take the more conservative of the photometric and
geometric counts and then verify with a point-by-point calculation.

Assumptions
-----------
- UF is an area utilization factor from the luminaire photometry at the
  actual height, tilt and aiming. It is an input, not computed here.
- The method yields average illuminance only; it does not prove
  uniformity or glare.
- Typical high-mast mounting heights in outdoor practice are about
  18 m to 45 m, often with several flood or area luminaires on one
  lowering headframe. Those figures are descriptive, not a standard
  requirement.
- This tool sizes lighting equipment for illuminance. It does not size
  any power-generation or stored-energy system.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .validation import require_positive, require_unit_interval


@dataclass(frozen=True)
class AreaLightingResult:
    target_illuminance_lx: float
    area_m2: float
    luminous_flux_lm: float
    utilization_factor: float
    maintenance_factor: float
    exact_luminaire_count: float
    luminaires_required: int
    luminaires_per_mast: int
    masts_required: int
    installed_luminaires: int
    achieved_illuminance_lx: float
    formula: str = "N = (E_target * A) / (Phi * UF * MF)"

    def as_dict(self) -> dict[str, object]:
        return {
            "target_illuminance_lx": self.target_illuminance_lx,
            "area_m2": self.area_m2,
            "luminous_flux_lm": self.luminous_flux_lm,
            "utilization_factor": self.utilization_factor,
            "maintenance_factor": self.maintenance_factor,
            "exact_luminaire_count": self.exact_luminaire_count,
            "luminaires_required": self.luminaires_required,
            "luminaires_per_mast": self.luminaires_per_mast,
            "masts_required": self.masts_required,
            "installed_luminaires": self.installed_luminaires,
            "achieved_illuminance_lx": self.achieved_illuminance_lx,
            "formula": self.formula,
        }


@dataclass(frozen=True)
class MastGridSuggestion:
    length_m: float
    width_m: float
    mounting_height_m: float
    spacing_to_height: float
    target_spacing_m: float
    masts_along_length: int
    masts_along_width: int
    total_masts: int
    actual_spacing_length_m: float
    actual_spacing_width_m: float
    note: str

    def as_dict(self) -> dict[str, object]:
        return {
            "length_m": self.length_m,
            "width_m": self.width_m,
            "mounting_height_m": self.mounting_height_m,
            "spacing_to_height": self.spacing_to_height,
            "target_spacing_m": self.target_spacing_m,
            "masts_along_length": self.masts_along_length,
            "masts_along_width": self.masts_along_width,
            "total_masts": self.total_masts,
            "actual_spacing_length_m": self.actual_spacing_length_m,
            "actual_spacing_width_m": self.actual_spacing_width_m,
            "note": self.note,
        }


def luminaires_for_area(
    target_e_avg_lx: float,
    area_m2: float,
    luminous_flux_lm: float,
    utilization_factor: float,
    maintenance_factor: float,
    luminaires_per_mast: int = 1,
) -> AreaLightingResult:
    """Return luminaire and mast counts for an area at a target E_avg."""
    target = require_positive("target_e_avg_lx", target_e_avg_lx)
    area = require_positive("area_m2", area_m2)
    phi = require_positive("luminous_flux_lm", luminous_flux_lm)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    if luminaires_per_mast < 1:
        raise ValueError("luminaires_per_mast must be an integer >= 1.")
    per_mast = int(luminaires_per_mast)
    exact = (target * area) / (phi * uf * mf)
    n_luminaires = max(1, math.ceil(exact - 1e-12))
    n_masts = max(1, math.ceil(n_luminaires / per_mast))
    installed = n_masts * per_mast
    achieved = (installed * phi * uf * mf) / area
    return AreaLightingResult(
        target_illuminance_lx=target,
        area_m2=area,
        luminous_flux_lm=phi,
        utilization_factor=uf,
        maintenance_factor=mf,
        exact_luminaire_count=exact,
        luminaires_required=n_luminaires,
        luminaires_per_mast=per_mast,
        masts_required=n_masts,
        installed_luminaires=installed,
        achieved_illuminance_lx=achieved,
    )


def suggest_mast_grid(
    length_m: float,
    width_m: float,
    mounting_height_m: float,
    spacing_to_height: float = 3.0,
) -> MastGridSuggestion:
    """Suggest a regular mast grid from length, width and an S/H ratio.

    Masts are imagined inset by about half a spacing from each edge, so
    the number along a side is at least 1 and otherwise
    ceil(dimension / target_spacing). Actual spacings are the site
    dimensions divided by those counts (centre-to-centre if one mast,
    otherwise a simple equal division of the overall length). This is a
    geometric sketch, not a wind, foundation or aiming study.
    """
    length = require_positive("length_m", length_m)
    width = require_positive("width_m", width_m)
    height = require_positive("mounting_height_m", mounting_height_m)
    ratio = require_positive("spacing_to_height", spacing_to_height)
    target = ratio * height
    nx = max(1, math.ceil(length / target - 1e-12))
    ny = max(1, math.ceil(width / target - 1e-12))
    actual_x = length / nx
    actual_y = width / ny
    return MastGridSuggestion(
        length_m=length,
        width_m=width,
        mounting_height_m=height,
        spacing_to_height=ratio,
        target_spacing_m=target,
        masts_along_length=nx,
        masts_along_width=ny,
        total_masts=nx * ny,
        actual_spacing_length_m=actual_x,
        actual_spacing_width_m=actual_y,
        note=(
            "Geometric planning grid only. Compare this mast count with the "
            "lumen-method count and use the more conservative figure, then "
            "verify with a point-by-point photometric calculation. "
            "Typical planning S/H for high-mast area lighting is about 2.5 to 3.5."
        ),
    )
