from street_lighting_calculator import (
    DEFAULT_Q0,
    get_lighting_class,
    list_classes,
    luminance_to_approx_illuminance,
    suggest_lighting_class,
)
import pytest


def test_m3_indicative_values():
    m3 = get_lighting_class("m3")
    assert m3.class_id == "M3"
    assert m3.family == "M"
    assert m3.average_luminance_cd_m2 == 1.00
    assert m3.overall_uniformity_uo == 0.40
    assert m3.longitudinal_uniformity_ul == 0.60
    assert m3.approximate_illuminance_lx == pytest.approx(round(1.00 / DEFAULT_Q0, 2))


def test_c3_and_p4_illuminance():
    c3 = get_lighting_class("C3")
    assert c3.average_illuminance_lx == 15.0
    assert c3.overall_uniformity_uo == 0.40
    p4 = get_lighting_class("P4")
    assert p4.average_illuminance_lx == 5.0
    assert p4.minimum_illuminance_lx == 1.0
    assert p4.overall_uniformity_uo == pytest.approx(0.2)


def test_custom_q0_changes_only_m_class_lux():
    m3 = get_lighting_class("M3", q0=0.10)
    assert m3.approximate_illuminance_lx == pytest.approx(10.0)
    c2 = get_lighting_class("C2", q0=0.10)
    assert c2.average_illuminance_lx == 20.0


def test_unknown_class_raises():
    with pytest.raises(ValueError, match="Unknown lighting class"):
        get_lighting_class("Z9")


def test_list_families():
    assert len(list_classes()) == 18
    assert [c.class_id for c in list_classes("M")] == [f"M{i}" for i in range(1, 7)]
    assert list_classes("C")[0].class_id == "C0"


def test_luminance_conversion():
    assert luminance_to_approx_illuminance(1.0, q0=0.07) == pytest.approx(1.0 / 0.07)


def test_suggest_urban_arterial():
    result = suggest_lighting_class(
        "traffic_route", design_speed_kmh=50, traffic_volume="high", complexity="medium"
    )
    # speed 50 starts at M4; high volume tightens one step -> M3
    assert result.suggested_class == "M3"
    assert result.family == "M"
    assert "M2" in result.alternatives and "M4" in result.alternatives


def test_suggest_conflict_and_pedestrian():
    c = suggest_lighting_class(
        "conflict_area", design_speed_kmh=50, traffic_volume="high", complexity="high"
    )
    # start C3, speed 50 typical (no shift), high volume -1, high complexity -1 -> C1
    assert c.suggested_class == "C1"
    p = suggest_lighting_class(
        "pedestrian_or_residential",
        pedestrian_activity="medium",
        traffic_volume="low",
        complexity="low",
    )
    # start P4, low+low relaxes to P5
    assert p.suggested_class == "P5"
