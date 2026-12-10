"""Average illuminance and pole spacing by the lumen method.

The lumen method (also called the zonal-cavity or utilization-factor
method in area lighting) estimates *average* maintained illuminance on
a rectangular strip of road or paved area:

    E_avg = (Phi * n * UF * MF) / (S * W)

where

    Phi  luminaire bare luminous flux, in lumens (lm)
    n    number of luminaires serving one longitudinal span of length S
    UF   utilization factor (fraction of bare flux reaching the strip)
    MF   maintenance factor (also called light-loss factor), maintained
         flux / initial flux
    S    longitudinal pole spacing, in metres
    W    width of the lit strip (usually the carriageway), in metres

Rearranged for maximum spacing at a target average illuminance:

    S_max = (Phi * n * UF * MF) / (E_target * W)

Assumptions and limits
----------------------
- This is an *average* method. It does not compute point illuminance,
  luminance, uniformity, glare, or surround / edge ratios.
- UF must come from the luminaire photometric file (utilization curve
  or I-table) for the actual mounting height, road width, overhang and
  tilt. A guessed UF makes the result a guess.
- MF must reflect dirt, lumen depreciation, and the planned cleaning /
  replacement cycle (see guidance such as CIE 154). This tool does not
  calculate MF.
- n = 1 for single-sided layout. n = 2 for opposite or staggered
  layouts when S is the spacing along *one* row and both rows light the
  same strip of length S and width W.
- Results are for preliminary design. A project should be checked with
  a point-by-point calculation using manufacturer photometry
  (EN 13201-3 / CIE 140 calculation methods).
"""

from __future__ import annotations

from dataclasses import dataclass

from .validation import require_positive, require_unit_interval


@dataclass(frozen=True)
class IlluminanceResult:
    average_illuminance_lx: float
    luminous_flux_lm: float
    luminaires_per_span: int
    utilization_factor: float
    maintenance_factor: float
    spacing_m: float
    width_m: float
    area_m2: float
    useful_flux_lm: float
    formula: str = "E_avg = (Phi * n * UF * MF) / (S * W)"

    def as_dict(self) -> dict[str, object]:
        return {
            "average_illuminance_lx": self.average_illuminance_lx,
            "luminous_flux_lm": self.luminous_flux_lm,
            "luminaires_per_span": self.luminaires_per_span,
            "utilization_factor": self.utilization_factor,
            "maintenance_factor": self.maintenance_factor,
            "spacing_m": self.spacing_m,
            "width_m": self.width_m,
            "area_m2": self.area_m2,
            "useful_flux_lm": self.useful_flux_lm,
            "formula": self.formula,
        }


@dataclass(frozen=True)
class SpacingResult:
    max_spacing_m: float
    target_illuminance_lx: float
    luminous_flux_lm: float
    luminaires_per_span: int
    utilization_factor: float
    maintenance_factor: float
    width_m: float
    useful_flux_lm: float
    formula: str = "S_max = (Phi * n * UF * MF) / (E_target * W)"
    note: str = (
        "This spacing meets the target *average* illuminance only. "
        "Uniformity often requires a tighter spacing-to-mounting-height "
        "ratio (typically around 3 to 4 for street lighting). Check the "
        "layout helper and a point-by-point photometric calculation."
    )

    def as_dict(self) -> dict[str, object]:
        return {
            "max_spacing_m": self.max_spacing_m,
            "target_illuminance_lx": self.target_illuminance_lx,
            "luminous_flux_lm": self.luminous_flux_lm,
            "luminaires_per_span": self.luminaires_per_span,
            "utilization_factor": self.utilization_factor,
            "maintenance_factor": self.maintenance_factor,
            "width_m": self.width_m,
            "useful_flux_lm": self.useful_flux_lm,
            "formula": self.formula,
            "note": self.note,
        }


def _useful_flux(phi: float, n: int, uf: float, mf: float) -> float:
    return phi * n * uf * mf


def average_illuminance(
    luminous_flux_lm: float,
    utilization_factor: float,
    maintenance_factor: float,
    spacing_m: float,
    width_m: float,
    luminaires_per_span: int = 1,
) -> IlluminanceResult:
    """Return maintained average illuminance on a strip of size S by W."""
    phi = require_positive("luminous_flux_lm", luminous_flux_lm)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    spacing = require_positive("spacing_m", spacing_m)
    width = require_positive("width_m", width_m)
    if luminaires_per_span < 1:
        raise ValueError("luminaires_per_span must be an integer >= 1.")
    n = int(luminaires_per_span)
    useful = _useful_flux(phi, n, uf, mf)
    area = spacing * width
    e_avg = useful / area
    return IlluminanceResult(
        average_illuminance_lx=e_avg,
        luminous_flux_lm=phi,
        luminaires_per_span=n,
        utilization_factor=uf,
        maintenance_factor=mf,
        spacing_m=spacing,
        width_m=width,
        area_m2=area,
        useful_flux_lm=useful,
    )


def max_pole_spacing(
    luminous_flux_lm: float,
    utilization_factor: float,
    maintenance_factor: float,
    target_e_avg_lx: float,
    width_m: float,
    luminaires_per_span: int = 1,
) -> SpacingResult:
    """Return the maximum spacing that still meets a target E_avg."""
    phi = require_positive("luminous_flux_lm", luminous_flux_lm)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    target = require_positive("target_e_avg_lx", target_e_avg_lx)
    width = require_positive("width_m", width_m)
    if luminaires_per_span < 1:
        raise ValueError("luminaires_per_span must be an integer >= 1.")
    n = int(luminaires_per_span)
    useful = _useful_flux(phi, n, uf, mf)
    spacing = useful / (target * width)
    return SpacingResult(
        max_spacing_m=spacing,
        target_illuminance_lx=target,
        luminous_flux_lm=phi,
        luminaires_per_span=n,
        utilization_factor=uf,
        maintenance_factor=mf,
        width_m=width,
        useful_flux_lm=useful,
    )


def required_luminous_flux(
    target_e_avg_lx: float,
    utilization_factor: float,
    maintenance_factor: float,
    spacing_m: float,
    width_m: float,
    luminaires_per_span: int = 1,
) -> float:
    """Bare flux per luminaire needed to reach a target E_avg, in lumens."""
    target = require_positive("target_e_avg_lx", target_e_avg_lx)
    uf = require_unit_interval("utilization_factor", utilization_factor)
    mf = require_unit_interval("maintenance_factor", maintenance_factor)
    spacing = require_positive("spacing_m", spacing_m)
    width = require_positive("width_m", width_m)
    if luminaires_per_span < 1:
        raise ValueError("luminaires_per_span must be an integer >= 1.")
    n = int(luminaires_per_span)
    return (target * spacing * width) / (n * uf * mf)
