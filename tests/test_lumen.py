import pytest

from street_lighting_calculator import (
    average_illuminance,
    max_pole_spacing,
    required_luminous_flux,
)


def test_worked_example_average_illuminance():
    # Phi=18000 lm, UF=0.48, MF=0.80, S=32 m, W=7 m, n=1
    # useful flux = 18000 * 0.48 * 0.80 = 6912 lm
    # area = 224 m2 -> E = 30.85714... lx
    result = average_illuminance(18000, 0.48, 0.80, 32, 7, 1)
    assert result.useful_flux_lm == pytest.approx(6912)
    assert result.area_m2 == pytest.approx(224)
    assert result.average_illuminance_lx == pytest.approx(6912 / 224)


def test_worked_example_max_spacing_opposite():
    # Same luminaire, n=2, target 15 lx, W=7 m
    # S = 13824 / (15 * 7) = 131.65714... m
    result = max_pole_spacing(18000, 0.48, 0.80, 15, 7, 2)
    assert result.useful_flux_lm == pytest.approx(13824)
    assert result.max_spacing_m == pytest.approx(13824 / 105)


def test_required_flux_round_trip():
    e = average_illuminance(18000, 0.48, 0.80, 32, 7, 1)
    flux = required_luminous_flux(e.average_illuminance_lx, 0.48, 0.80, 32, 7, 1)
    assert flux == pytest.approx(18000)


def test_invalid_inputs():
    with pytest.raises(ValueError):
        average_illuminance(0, 0.4, 0.8, 30, 7)
    with pytest.raises(ValueError):
        average_illuminance(10000, 1.2, 0.8, 30, 7)
    with pytest.raises(ValueError):
        max_pole_spacing(10000, 0.4, 0, 15, 7)
    with pytest.raises(ValueError):
        average_illuminance(10000, 0.4, 0.8, 30, 7, 0)
