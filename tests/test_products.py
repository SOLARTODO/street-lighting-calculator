import pytest

from street_lighting_calculator import PRODUCT_CATEGORIES, suggest_product_categories
from street_lighting_calculator.__main__ import main


def ids(result):
    return [m["category_id"] for m in result["matches"]]


def test_pedestrian_low_height_points_to_courtyard_lights():
    r = suggest_product_categories("pedestrian", 4)
    assert ids(r) == ["courtyard-light", "solar-streetlight"]
    assert r["matches"][0]["url"] == "https://mall.solartodo.com/c/solar-courtyard-light"


def test_family_letter_is_accepted():
    assert suggest_product_categories("P")["application"] == "pedestrian"
    assert suggest_product_categories("m", 10)["application"] == "road"
    assert suggest_product_categories("C")["application"] == "conflict_area"


def test_road_mid_height():
    assert ids(suggest_product_categories("road", 10)) == [
        "led-street-light-head", "sectional-tapered-pole", "smart-streetlight", "solar-streetlight",
    ]


def test_road_tall_pole_drops_solar_streetlight():
    assert "solar-streetlight" not in ids(suggest_product_categories("road", 13))


def test_conflict_area_adds_smart_pole_configurator():
    assert "smart-pole-configurator" in ids(suggest_product_categories("conflict_area", 10))


def test_high_mast_by_height_and_by_area():
    assert ids(suggest_product_categories("road", 20))[0] == "high-mast-pole"
    assert ids(suggest_product_categories("area")) == ["high-mast-pole", "smart-streetlight"]


def test_pedestrian_tall_pole_uses_street_light_heads():
    assert ids(suggest_product_categories("pedestrian", 6))[0] == "led-street-light-head"


def test_invalid_inputs():
    with pytest.raises(ValueError):
        suggest_product_categories("tunnel")
    with pytest.raises(ValueError):
        suggest_product_categories("road", 0)


def test_all_urls_are_solartodo_pages_and_never_forbidden_lines():
    banned = ("residential", "solar-security-camera", "surveillance", "solar-pv", "energy-storage",
              "battery", "mppt", "solar-panel")
    for c in PRODUCT_CATEGORIES.values():
        assert c["url"].startswith(("https://solartodo.com/", "https://mall.solartodo.com/"))
        assert not any(b in c["url"] for b in banned)


def test_cli_products(capsys):
    assert main(["products", "area"]) == 0
    assert "pole-high-mast" in capsys.readouterr().out


def test_nan_is_rejected_as_non_positive():
    from street_lighting_calculator import average_illuminance

    with pytest.raises(ValueError):
        average_illuminance(float("nan"), 0.48, 0.8, 32, 7, 1)
