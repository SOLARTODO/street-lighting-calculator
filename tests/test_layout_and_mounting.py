import pytest

from street_lighting_calculator import (
    check_layout,
    recommended_spacing,
    spacing_capped_by_ratio,
    suggest_arrangement,
    suggest_mounting_height,
)


def test_recommended_spacing():
    assert recommended_spacing(10, 3.5) == pytest.approx(35)


def test_layout_flags_wide_spacing():
    ok = check_layout(spacing_m=32, mounting_height_m=10, road_width_m=7, arrangement="single_sided")
    assert ok.spacing_to_height == pytest.approx(3.2)
    assert ok.ok_for_preliminary_use
    assert ok.flags == ()

    review = check_layout(45, 10, 7, "single_sided")
    assert any("review uniformity" in f for f in review.flags)
    assert review.ok_for_preliminary_use is False

    poor = check_layout(55, 10, 7, "single_sided")
    assert any("likely to give poor uniformity" in f for f in poor.flags)


def test_single_sided_wide_road_flag():
    result = check_layout(30, 8, 14, "single_sided")
    assert any("under-lit" in f for f in result.flags)


def test_spacing_capped_binds_on_ratio():
    # Photometric S_max is very large (see worked opposite example ~131 m);
    # a 10 m height with max S/H = 4 caps spacing at 40 m.
    result = spacing_capped_by_ratio(
        luminous_flux_lm=18000,
        utilization_factor=0.48,
        maintenance_factor=0.80,
        target_e_avg_lx=15,
        width_m=7,
        mounting_height_m=10,
        arrangement="opposite",
        max_s_over_h=4.0,
    )
    assert result["binding_constraint"] == "spacing_to_height"
    assert result["recommended_spacing_m"] == pytest.approx(40)
    assert result["achieved_average_illuminance_lx"] > 15


def test_mounting_height_and_arrangement():
    single = suggest_mounting_height(7, "single_sided")
    assert 6 <= single.suggested_height_m <= 14
    assert single.suggested_spacing_m == pytest.approx(single.suggested_height_m * 3.5)
    assert suggest_arrangement(7, 10) == "single_sided"
    assert suggest_arrangement(18, 10) == "opposite"

    mast = suggest_mounting_height(80, "high_mast")
    assert 18 <= mast.suggested_height_m <= 45
