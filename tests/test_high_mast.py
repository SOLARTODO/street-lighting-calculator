import pytest

from street_lighting_calculator import luminaires_for_area, suggest_mast_grid


def test_worked_example_high_mast_counts():
    # A = 120 * 80 = 9600 m2, E=20 lx, Phi=90000 lm, UF=0.55, MF=0.75
    # N = 192000 / 37125 = 5.1717... -> 6 luminaires
    # 6 per mast -> 1 mast photometrically; installed 6; achieved > 20 lx
    result = luminaires_for_area(20, 9600, 90000, 0.55, 0.75, luminaires_per_mast=6)
    assert result.area_m2 == pytest.approx(9600)
    assert result.exact_luminaire_count == pytest.approx(192000 / 37125)
    assert result.luminaires_required == 6
    assert result.masts_required == 1
    assert result.installed_luminaires == 6
    assert result.achieved_illuminance_lx > 20


def test_high_mast_rounds_up_masts():
    # Need slightly more than 6 luminaires -> 2 masts at 6 per mast
    result = luminaires_for_area(20, 15000, 90000, 0.55, 0.75, 6)
    # N = (20*15000)/(90000*0.55*0.75) = 300000/37125 = 8.0808 -> 9 lums, 2 masts
    assert result.luminaires_required == 9
    assert result.masts_required == 2
    assert result.installed_luminaires == 12


def test_mast_grid_geometry():
    # 120 x 80 m, H=25 m, S/H=3 -> target 75 m -> ceil(120/75)=2, ceil(80/75)=2 -> 4 masts
    grid = suggest_mast_grid(120, 80, 25, 3.0)
    assert grid.target_spacing_m == pytest.approx(75)
    assert grid.masts_along_length == 2
    assert grid.masts_along_width == 2
    assert grid.total_masts == 4
    assert grid.actual_spacing_length_m == pytest.approx(60)
    assert grid.actual_spacing_width_m == pytest.approx(40)


def test_rejects_non_positive_area():
    with pytest.raises(ValueError):
        luminaires_for_area(20, 0, 90000, 0.55, 0.75, 6)
