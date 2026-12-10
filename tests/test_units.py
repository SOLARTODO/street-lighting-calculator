import math

import pytest

from street_lighting_calculator import (
    add_imperial, average_illuminance, check_layout, from_metric, to_metric, unit_label,
)
from street_lighting_calculator.__main__ import main


def test_exact_definitions():
    assert to_metric("length", 100, "imperial") == pytest.approx(30.48)
    assert from_metric("length", 30.48, "imperial") == pytest.approx(100)
    assert to_metric("area", 100, "imperial") == pytest.approx(9.290304)
    assert to_metric("illuminance", 1, "imperial") == pytest.approx(10.7639104167)
    assert from_metric("illuminance", 10.7639104167, "imperial") == pytest.approx(1)
    assert to_metric("speed", 31, "imperial") == pytest.approx(49.889664)


def test_metric_is_identity_and_round_trip():
    for q in ("length", "area", "illuminance", "speed"):
        assert to_metric(q, 12.5, "metric") == 12.5
        assert from_metric(q, to_metric(q, 12.5, "imperial"), "imperial") == pytest.approx(12.5)


def test_labels():
    assert unit_label("length", "imperial") == "ft"
    assert unit_label("illuminance", "metric") == "lx"
    assert unit_label("area", "imperial") == "ft2"
    assert unit_label("speed", "imperial") == "mph"


@pytest.mark.parametrize("bad", ["", "feet", None])
def test_bad_system(bad):
    with pytest.raises(ValueError):
        unit_label("length", bad)


def test_bad_quantity_and_values():
    with pytest.raises(ValueError):
        to_metric("mass", 1, "metric")
    for v in (float("nan"), float("inf")):
        with pytest.raises(ValueError):
            to_metric("length", v, "imperial")


def test_calculation_is_unit_independent():
    # 105 ft spacing, 32.8084 ft height, 23 ft width equals the metric case.
    a = check_layout(to_metric("length", 105, "imperial"), to_metric("length", 32.8084, "imperial"),
                     to_metric("length", 23, "imperial"), "single_sided")
    b = check_layout(32.004, 10.0, 7.0104, "single_sided")
    assert a.spacing_to_height == pytest.approx(b.spacing_to_height, rel=1e-4)


def test_add_imperial_adds_siblings_only():
    r = average_illuminance(18000, 0.48, 0.8, 32, 7, 1).as_dict()
    out = add_imperial(r)
    for k, v in r.items():
        assert out[k] == v
    assert out["spacing_ft"] == pytest.approx(32 / 0.3048)
    assert out["average_illuminance_fc"] == pytest.approx(r["average_illuminance_lx"] / 10.7639104167)
    assert out["area_ft2"] == pytest.approx(r["area_m2"] / 0.09290304)
    assert "spacing_ft" not in r


def test_add_imperial_nested_and_lists():
    out = add_imperial({"a": [{"x_m": 3.048}], "flag_m": True, "bad_m": math.nan})
    assert out["a"][0]["x_ft"] == pytest.approx(10)
    assert "flag_ft" not in out and "bad_ft" not in out


def test_cli_imperial_inputs(capsys):
    assert main(["--units", "imperial", "layout", "--spacing", "105", "--height", "32.8084", "--width", "23"]) == 0
    import json
    out = json.loads(capsys.readouterr().out)
    assert out["spacing_m"] == pytest.approx(32.004)
    assert out["spacing_ft"] == pytest.approx(105)
    assert "Preliminary selection reference only" in out["preliminary_note"]


def test_cli_convert(capsys):
    assert main(["convert", "length", "30"]) == 0
    import json
    out = json.loads(capsys.readouterr().out)
    assert out["output"] == {"value": pytest.approx(98.4252, rel=1e-5), "unit": "ft"}
    assert main(["--units", "imperial", "convert", "illuminance", "1"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["output"]["unit"] == "lx"
