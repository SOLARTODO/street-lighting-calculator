"""Dimming-profile energy estimate for the luminaires only (v2.1.0)."""
import json
import re
from pathlib import Path

import pytest

from street_lighting_calculator import PRELIMINARY_LABEL, __version__, dimming_energy, dimming_preset
from street_lighting_calculator.__main__ import main

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "docs" / "schema" / "dimming-energy.schema.json").read_text()
)
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _validate(value, schema, path="$"):
    """Small JSON Schema subset validator (type, required, additionalProperties, enum, const,
    pattern, minimum, maximum, exclusiveMinimum, minItems, items) - no extra dependencies."""
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        ok = False
        for t in types:
            if t == "number":
                ok |= isinstance(value, (int, float)) and not isinstance(value, bool)
            elif t == "integer":
                ok |= isinstance(value, int) and not isinstance(value, bool)
            else:
                ok |= isinstance(value, _TYPES[t])
        assert ok, f"{path}: {value!r} is not {types}"
    if value is None:
        return
    if "enum" in schema:
        assert value in schema["enum"], path
    if "const" in schema:
        assert value == schema["const"], path
    if isinstance(value, str) and "pattern" in schema:
        assert re.search(schema["pattern"], value), path
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema:
            assert value >= schema["minimum"] - 1e-9, path
        if "maximum" in schema:
            assert value <= schema["maximum"] + 1e-9, path
        if "exclusiveMinimum" in schema:
            assert value > schema["exclusiveMinimum"], path
    if isinstance(value, dict):
        for k in schema.get("required", []):
            assert k in value, f"{path}: missing {k}"
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                _validate(v, props[k], f"{path}.{k}")
            elif extra is False:
                raise AssertionError(f"{path}: unexpected key {k}")
            elif isinstance(extra, dict):
                _validate(v, extra, f"{path}.{k}")
    if isinstance(value, list):
        assert len(value) >= schema.get("minItems", 0), path
        for i, v in enumerate(value):
            if "items" in schema:
                _validate(v, schema["items"], f"{path}[{i}]")


def test_full_night_has_no_saving():
    r = dimming_energy(60, 50, preset="full_night", night_hours=12)
    assert r["luminaire_count"] == 50
    assert r["annual_energy_without_dimming_kwh"] == pytest.approx(60 * 50 * 12 * 365 / 1000)
    assert r["annual_energy_with_dimming_kwh"] == pytest.approx(r["annual_energy_without_dimming_kwh"])
    assert r["saving_pct"] == pytest.approx(0)
    assert r["average_output_level_pct"] == pytest.approx(100)


def test_midnight_50_saves_a_quarter_on_a_centred_night():
    r = dimming_energy(60, 50, preset="midnight_50", night_hours=12)
    assert r["annual_energy_without_dimming_kwh"] == pytest.approx(13140.0)
    assert r["annual_energy_with_dimming_kwh"] == pytest.approx(9855.0)
    assert r["saving_pct"] == pytest.approx(25.0)
    assert r["annual_energy_per_luminaire_kwh"] == pytest.approx(197.1)
    assert r["equivalent_full_output_hours_per_night"] == pytest.approx(9.0)


def test_hours_before_midnight_shifts_the_step():
    r = dimming_energy(120, 20, 2, preset="midnight_30", night_hours=11.5, hours_before_midnight=4)
    assert r["luminaire_count"] == 40
    assert [b["hours"] for b in r["blocks"]] == [4, 7.5]
    assert r["equivalent_full_output_hours_per_night"] == pytest.approx(4 + 7.5 * 0.3)
    assert r["connected_load_kw"] == pytest.approx(4.8)


def test_motion_sensing_effective_level_and_standby():
    r = dimming_energy(60, 50, preset="motion_sensing", night_hours=12, standby_power_w=0.5)
    assert r["motion_sensing"] == {"boost_pct": 100.0, "occupancy_pct": 20.0}
    assert r["blocks"][1]["effective_level_pct"] == pytest.approx(36.0)
    sb = 50 * 0.5 * 24 * 365 / 1000
    assert r["annual_standby_energy_kwh"] == pytest.approx(sb)
    assert r["annual_energy_with_dimming_kwh"] == pytest.approx(50 * 60 * (6 + 6 * 0.36) * 365 / 1000 + sb)
    assert any("Standby power" in n for n in r["notes"])
    # user values override the preset motion values
    r2 = dimming_energy(60, 50, preset="motion_sensing", night_hours=12, motion_boost_pct=80, motion_occupancy_pct=35)
    assert r2["blocks"][1]["effective_level_pct"] == pytest.approx(20 + 0.35 * 60)


def test_custom_blocks_and_off_block():
    r = dimming_energy(30, 10, blocks=[(6, 100), (4, 0), (2, 60)])
    assert r["night_hours"] == 12
    assert r["equivalent_full_output_hours_per_night"] == pytest.approx(7.2)
    assert r["saving_pct"] == pytest.approx(40.0)
    r2 = dimming_energy(45, 120, blocks=[{"hours": 4, "level_pct": 100}, {"hours": 8, "level_pct": 50}],
                        nights_per_year=350)
    assert r2["annual_operating_hours"] == pytest.approx(12 * 350)


def test_motion_does_not_lower_blocks_above_boost():
    r = dimming_energy(90, 30, blocks=[(5, 100), (7, 30)], night_hours=12, motion_boost_pct=70, motion_occupancy_pct=50)
    assert r["blocks"][0]["effective_level_pct"] == 100
    assert r["blocks"][1]["effective_level_pct"] == pytest.approx(50)


def test_emissions_only_with_user_factor():
    assert dimming_energy(60, 50, preset="midnight_50", night_hours=12)["emissions"] is None
    r = dimming_energy(60, 50, preset="midnight_50", night_hours=12, emission_factor_kg_per_kwh=0.5)
    assert r["emissions"]["factor_source"] == "entered by the user"
    assert r["emissions"]["annual_kg_avoided"] == pytest.approx(3285 * 0.5)


@pytest.mark.parametrize("kwargs, msg", [
    (dict(luminaire_power_w=0, poles=1, preset="full_night", night_hours=12), "luminaire_power_w"),
    (dict(luminaire_power_w=60, poles=1.5, preset="full_night", night_hours=12), "whole numbers"),
    (dict(luminaire_power_w=60, poles=1), "at least one schedule block"),
    (dict(luminaire_power_w=60, poles=1, preset="midnight_50"), "night_hours"),
    (dict(luminaire_power_w=60, poles=1, preset="midnight_50", night_hours=12, blocks=[(12, 100)]), "not both"),
    (dict(luminaire_power_w=60, poles=1, blocks=[(12, 120)]), "between 0 and 100"),
    (dict(luminaire_power_w=60, poles=1, blocks=[(20, 100), (6, 50)]), "24 h"),
    (dict(luminaire_power_w=60, poles=1, blocks=[(6, 100), (5, 50)], night_hours=12), "make them equal"),
    (dict(luminaire_power_w=60, poles=1, blocks=[(12, 50)], motion_boost_pct=100), "both"),
    (dict(luminaire_power_w=60, poles=1, preset="midnight_50", night_hours=10, hours_before_midnight=11), "exceed"),
    (dict(luminaire_power_w=60, poles=1, preset="dusk", night_hours=10), "preset must be one of"),
    (dict(luminaire_power_w=60, poles=1, preset="full_night", night_hours=12, nights_per_year=400), "366"),
    (dict(luminaire_power_w=60, poles=1, preset="full_night", night_hours=12, emission_factor_kg_per_kwh=-1), "emission"),
])
def test_validation(kwargs, msg):
    with pytest.raises(ValueError, match=msg):
        dimming_energy(**kwargs)


def test_preset_helper():
    p = dimming_preset("midnight-50", 12, 5)
    assert p["preset"] == "midnight_50"
    assert p["blocks"] == [{"hours": 5, "level_pct": 100.0}, {"hours": 7, "level_pct": 50.0}]
    assert dimming_preset("full_night", 11)["blocks"] == [{"hours": 11, "level_pct": 100.0}]
    assert len(dimming_preset("midnight_50", 10, 0)["blocks"]) == 1


def test_output_conforms_to_schema_and_links():
    cases = [
        dimming_energy(60, 50, preset="full_night", night_hours=12),
        dimming_energy(60, 50, preset="motion_sensing", night_hours=12, standby_power_w=0.5,
                       emission_factor_kg_per_kwh=0.4),
        dimming_energy(45, 120, blocks=[(4, 100), (2, 70), (5, 40), (1, 100)], nights_per_year=350),
    ]
    for r in cases:
        _validate(json.loads(json.dumps(r)), SCHEMA)
        urls = [m["url"] for m in r["matching_product_categories"]]
        assert "https://solartodo.com/products/smart-streetlight" in urls
        assert "https://mall.solartodo.com/c/led-street-light-head" in urls
        assert r["preliminary_note"] == PRELIMINARY_LABEL


def _keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k.lower()
            yield from _keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from _keys(v)


def test_no_prices_pv_or_battery_sizing_keys():
    r = dimming_energy(60, 50, preset="motion_sensing", night_hours=12, emission_factor_kg_per_kwh=0.4)
    for key in _keys(r):
        for word in ("price", "cost", "currency", "tariff", "battery", "panel", "pv", "autonomy", "solar"):
            assert word not in key, key


def test_cli_dimming(capsys):
    assert main(["dimming", "--power", "60", "--poles", "50", "--block", "6:100", "--block", "6:50"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["saving_pct"] == pytest.approx(25.0)
    assert out["preliminary_note"] == PRELIMINARY_LABEL
    assert main(["--format", "csv", "dimming", "--power", "60", "--poles", "50",
                 "--preset", "motion_sensing", "--night-hours", "12"]) == 0
    csv_text = capsys.readouterr().out
    assert "result.saving_pct" in csv_text and "version," + __version__ in csv_text
    assert main(["dimming", "--power", "60", "--poles", "5", "--block", "5"]) == 1
    assert "HOURS:LEVEL" in capsys.readouterr().err
