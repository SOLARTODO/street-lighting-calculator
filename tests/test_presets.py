import json

import pytest

from street_lighting_calculator import (
    PRESET_IDS,
    get_lighting_class,
    get_preset,
    list_presets,
    preset_plan,
)
from street_lighting_calculator.__main__ import main
from street_lighting_calculator.layout import LUMINAIRES_PER_SPAN, check_layout
from street_lighting_calculator.labels import PRELIMINARY_LABEL


def test_five_road_types():
    assert PRESET_IDS == ("residential_street", "urban_arterial", "highway", "car_park", "pathway")
    assert [p["preset_id"] for p in list_presets()] == list(PRESET_IDS)


@pytest.mark.parametrize("pid", PRESET_IDS)
def test_preset_is_consistent_with_class_table(pid):
    p = get_preset(pid)
    crit = get_lighting_class(p["class_id"])
    assert p["class_family"] == crit.family
    assert p["target_e_avg_lx"] == round(crit.approximate_illuminance_lx, 1)
    assert p["luminaires_per_span"] == LUMINAIRES_PER_SPAN[p["arrangement"]]
    assert 0 < p["utilization_factor"] <= 1 and 0 < p["maintenance_factor"] <= 1


@pytest.mark.parametrize("pid", PRESET_IDS)
def test_preset_geometry_passes_layout_check_at_its_cap(pid):
    p = get_preset(pid)
    spacing = p["mounting_height_m"] * p["max_s_over_h"]
    chk = check_layout(spacing, p["mounting_height_m"], p["width_m"], p["arrangement"])
    assert chk.flags == ()
    assert chk.ok_for_preliminary_use


def test_only_car_park_has_site_defaults():
    for p in list_presets():
        has = p["site_length_m"] is not None
        assert has == (p["preset_id"] == "car_park")
    cp = get_preset("car_park")
    assert (cp["site_length_m"], cp["site_width_m"], cp["luminaires_per_mast"]) == (60.0, 40.0, 2)


def test_id_normalisation_and_error():
    assert get_preset("Urban-Arterial")["preset_id"] == "urban_arterial"
    with pytest.raises(ValueError, match="preset_id must be one of"):
        get_preset("motorway")


def test_plan_uses_lesser_of_photometric_and_cap():
    r = preset_plan("highway", 35000)
    assert r["spacing"]["binding_constraint"] == "spacing_to_height"
    assert r["spacing"]["recommended_spacing_m"] == pytest.approx(49.0)
    low = preset_plan("highway", 8000)
    assert low["spacing"]["binding_constraint"] == "average_illuminance"
    assert low["spacing"]["recommended_spacing_m"] < 49.0
    assert r["preliminary_note"] == PRELIMINARY_LABEL


@pytest.mark.parametrize("bad", [0, -5, float("nan")])
def test_plan_rejects_bad_flux(bad):
    with pytest.raises(ValueError):
        preset_plan("pathway", bad)


def test_no_prices_or_energy_fields():
    text = json.dumps(list_presets()).lower()
    for word in ("price", "cost", "usd", "battery", "pv ", "solar panel", "kwh"):
        assert word not in text


def test_cli_presets_and_preset(capsys):
    assert main(["presets"]) == 0
    out = capsys.readouterr().out
    assert json.loads(out)  # list
    assert main(["preset", "car_park", "--flux", "16000"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["preset"]["class_id"] == "P2"
    assert doc["spacing"]["recommended_spacing_m"] == pytest.approx(30.0)
    assert doc["preliminary_note"] == PRELIMINARY_LABEL


def test_cli_imperial_adds_feet(capsys):
    assert main(["--units", "imperial", "preset", "pathway"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert doc["width_m"] == 3.0
    assert doc["width_ft"] == pytest.approx(9.8425, abs=1e-3)
    assert doc["mounting_height_ft"] == pytest.approx(13.1234, abs=1e-3)


def test_cli_export_csv(capsys):
    assert main(["--format", "csv", "preset", "highway"]) == 0
    assert "preset_id" in capsys.readouterr().out
