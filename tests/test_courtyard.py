"""Courtyard / pathway spacing mode (v1.6.0)."""
import json
import math

import pytest

from street_lighting_calculator import (
    PRELIMINARY_LABEL, courtyard_pathway_spacing, get_lighting_class, pole_count,
)
from street_lighting_calculator.__main__ import main


def test_p_class_target_comes_from_existing_table():
    for cid in ("P1", "P2", "P3", "P4", "P5", "P6"):
        r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class=cid)
        c = get_lighting_class(cid)
        assert r["target_e_avg_lx"] == c.average_illuminance_lx
        assert r["target_minimum_illuminance_lx"] == c.minimum_illuminance_lx
        assert r["p_class"]["class_id"] == cid
    assert courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="p4")["target_e_avg_lx"] == 5.0


def test_user_target_overrides_class_and_is_labelled():
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4", target_e_avg_lx=8)
    assert r["target_e_avg_lx"] == 8
    assert "user target" in r["target_source"]
    assert r["p_class"]["average_illuminance_lx"] == 5.0
    r2 = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, target_e_avg_lx=8)
    assert r2["p_class"] is None and r2["target_e_avg_lx"] == 8


def test_photometric_spacing_and_sh_cap():
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4", layout="staggered")
    # n = 2 for staggered: S_max = 4500*2*0.4*0.8/(5*3) = 192 m
    assert r["luminaires_per_span"] == 2
    assert r["photometric_max_spacing_m"] == pytest.approx(192.0)
    assert r["s_over_h_at_photometric_max"] == pytest.approx(48.0)
    assert r["s_over_h_cap_spacing_m"] == pytest.approx(16.0)
    assert r["recommended_spacing_m"] == pytest.approx(16.0)
    assert r["binding_constraint"] == "spacing_to_height"
    assert r["s_over_h_at_recommended"] == pytest.approx(4.0)
    # E at 16 m = 2880 / (16*3) = 60 lx
    assert r["achieved_average_illuminance_lx"] == pytest.approx(60.0)
    assert "planning practice, user-editable" in r["max_s_over_h_label"]


def test_single_side_uses_n1_and_average_illuminance_can_bind():
    r = courtyard_pathway_spacing(800, 0.3, 0.7, 4, 6, p_class="P2", layout="single_sided")
    assert r["luminaires_per_span"] == 1
    s_max = 800 * 1 * 0.3 * 0.7 / (10 * 4)
    assert r["photometric_max_spacing_m"] == pytest.approx(s_max)
    assert r["binding_constraint"] == "average_illuminance"
    assert r["recommended_spacing_m"] == pytest.approx(s_max)
    assert r["achieved_average_illuminance_lx"] == pytest.approx(10.0)


@pytest.mark.parametrize("layout,alias", [
    ("single_sided", "single_side"), ("opposite", "both_sides_opposite"), ("staggered", "both_sides_staggered"),
])
def test_layout_aliases(layout, alias):
    assert courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4", layout=alias)["layout"] == layout


def test_pole_counts():
    # L = 100 m, S = 15 m: row A 0..90 -> 7; row B 7.5..97.5 -> 7
    assert pole_count(100, 15, "single_sided")["pole_count"] == 7
    assert pole_count(100, 15, "opposite")["pole_count"] == 14
    st = pole_count(100, 15, "staggered")
    assert (st["poles_side_a"], st["poles_side_b"], st["pole_count"]) == (7, 7, 14)
    assert st["end_piece_m"] == pytest.approx(10.0)
    # L = 90 m, S = 15 m: row A 0..90 -> 7; row B 7.5..82.5 -> 6
    st = pole_count(90, 15, "staggered")
    assert (st["poles_side_a"], st["poles_side_b"], st["pole_count"]) == (7, 6, 13)
    assert st["end_piece_m"] == 0.0
    # short path: L < S/2 -> no pole on row B
    st = pole_count(7, 15, "staggered")
    assert (st["poles_side_a"], st["poles_side_b"], st["pole_count"]) == (1, 0, 1)
    # L exactly S/2 -> one pole on row B
    st = pole_count(7.5, 15, "staggered")
    assert (st["poles_side_a"], st["poles_side_b"], st["pole_count"]) == (1, 1, 2)


def test_pole_count_matches_explicit_enumeration():
    for L in (5, 12.3, 30, 47.9, 100, 233.3):
        for S in (3, 7.5, 16):
            a = sum(1 for i in range(10000) if i * S <= L + 1e-9)
            b = sum(1 for i in range(10000) if S / 2 + i * S <= L + 1e-9)
            assert pole_count(L, S, "single_sided")["pole_count"] == a
            assert pole_count(L, S, "opposite")["pole_count"] == 2 * a
            assert pole_count(L, S, "staggered")["pole_count"] == a + b


def test_poles_in_result_use_recommended_spacing():
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4", layout="staggered", path_length_m=100)
    assert r["poles"]["spacing_m"] == pytest.approx(r["recommended_spacing_m"])
    assert r["poles"]["pole_count"] == 13  # S = 16: A 0..96 -> 7, B 8..88 -> 6
    assert courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4")["poles"] is None


def test_matching_links_guides_and_examples():
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 6, p_class="P4")
    urls = [m["url"] for m in r["matching_product_categories"]]
    assert "https://mall.solartodo.com/c/solar-courtyard-light" in urls
    guides = [g["url"] for g in r["engineering_guides"]]
    assert "https://solartodo.com/guides/smart-streetlight-engineering-guide" in guides
    for u in guides + [p["url"] for p in r["example_products"]] + urls:
        assert u.startswith(("https://solartodo.com/", "https://mall.solartodo.com/")), u
    assert [p["product_id"] for p in r["example_products"]] == ["smart-streetlight-8m-campus-park", "solar-streetlight-6m-village-road"]
    assert r["preliminary_note"] == PRELIMINARY_LABEL

def test_tall_pole_note():
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 7, p_class="P4")
    assert any("above 6 m" in n for n in r["notes"])
    r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 6, p_class="P4")
    assert not any("above 6 m" in n for n in r["notes"])


@pytest.mark.parametrize("kwargs", [
    {},
    {"p_class": "M3"},
    {"p_class": "P7"},
    {"p_class": "P4", "layout": "zigzag"},
    {"p_class": "P4", "path_length_m": 0},
    {"p_class": "P4", "max_s_over_h": -1},
    {"target_e_avg_lx": 0},
])
def test_bad_inputs(kwargs):
    with pytest.raises(ValueError):
        courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, **kwargs)


def test_cli_courtyard_json_and_csv(capsys):
    assert main(["courtyard", "--flux", "4500", "--uf", "0.4", "--mf", "0.8", "--width", "3", "--height", "4",
                 "--p-class", "P4", "--layout", "staggered", "--length", "100"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["recommended_spacing_m"] == pytest.approx(16.0)
    assert out["poles"]["pole_count"] == 13
    assert out["preliminary_note"] == PRELIMINARY_LABEL
    assert main(["--units", "imperial", "--format", "json", "courtyard", "--flux", "4500", "--uf", "0.4", "--mf", "0.8",
                 "--width", "9.842519685", "--height", "13.12335958", "--e-avg", "0.4645159", "--length", "328.0839895"]) == 0
    doc = json.loads(capsys.readouterr().out)
    res = doc["result"]
    assert doc["command"] == "courtyard" and doc["units"] == "imperial"
    assert res["lit_width_m"] == pytest.approx(3.0, rel=1e-6)
    assert res["recommended_spacing_ft"] == pytest.approx(res["recommended_spacing_m"] / 0.3048)
    assert res["achieved_average_illuminance_fc"] == pytest.approx(res["achieved_average_illuminance_lx"] / 10.7639104167)
    assert main(["--format", "csv", "courtyard", "--flux", "4500", "--uf", "0.4", "--mf", "0.8", "--width", "3",
                 "--height", "4", "--p-class", "P4"]) == 0
    csv_text = capsys.readouterr().out
    assert "result.recommended_spacing_m" in csv_text
