"""Uniformity quick check from a point grid (v2.2.0)."""
import pytest

from street_lighting_calculator import PRELIMINARY_LABEL, parse_grid, uniformity_check
from street_lighting_calculator.__main__ import main

GRID = [[22, 18, 20], [19, 15, 17], [21, 16, 19]]


def test_statistics():
    r = uniformity_check(GRID)
    assert r["points"] == 9 and r["rows"] == 3 and r["columns"] == 3
    assert r["e_avg_lx"] == pytest.approx(167 / 9)
    assert r["e_min_lx"] == 15 and r["e_max_lx"] == 22
    assert r["overall_uniformity_uo"] == pytest.approx(15 / (167 / 9))
    assert r["min_over_max"] == pytest.approx(15 / 22)
    assert r["lowest_point"] == {"row": 2, "column": 2}
    assert r["row_stats"][0]["min_over_max"] == pytest.approx(18 / 22)
    assert r["checks"] == [] and r["all_checks_pass"] is None
    assert r["preliminary_note"] == PRELIMINARY_LABEL


def test_class_targets_pass_and_fail():
    ok = uniformity_check(GRID, class_id="P4")
    assert ok["all_checks_pass"] is True and ok["lighting_class"] == "P4"
    assert {c["name"] for c in ok["checks"]} == {"E_avg", "E_min", "Uo"}
    bad = uniformity_check(GRID, uo_target=0.9)
    assert bad["all_checks_pass"] is False
    assert bad["checks"][0]["name"] == "Uo" and bad["checks"][0]["pass"] is False


def test_own_targets_override_class():
    r = uniformity_check(GRID, class_id="P4", e_avg_target_lx=30)
    avg = [c for c in r["checks"] if c["name"] == "E_avg"][0]
    assert avg["target"] == 30 and avg["pass"] is False


def test_parse_grid_and_text_input():
    assert parse_grid("1, 2;3\n4 5 6\r\n\n") == [[1, 2, 3], [4, 5, 6]]
    assert uniformity_check("10 20\n30 40")["e_avg_lx"] == 25


@pytest.mark.parametrize("bad, msg", [
    ([], "at least one row"),
    ([[1, 2], [3]], "same number"),
    ([[5]], "at least two"),
    ([[1, -2]], "zero or positive"),
    ([[0, 0]], "All values are zero"),
])
def test_validation(bad, msg):
    with pytest.raises(ValueError, match=msg):
        uniformity_check(bad)


def test_m_class_and_bad_targets_rejected():
    with pytest.raises(ValueError, match="luminance based"):
        uniformity_check(GRID, class_id="M3")
    with pytest.raises(ValueError, match="at most 1"):
        uniformity_check(GRID, uo_target=1.5)
    with pytest.raises(ValueError, match="numbers"):
        parse_grid("1, x")


def test_links_are_solartodo_only_and_no_prices():
    r = uniformity_check(GRID)
    urls = [m["url"] for m in r["matching_product_categories"]] + [g["url"] for g in r["engineering_guides"]]
    assert urls and all(u.startswith(("https://solartodo.com/", "https://mall.solartodo.com/")) for u in urls)
    assert not any("surveillance" in u or "camera" in u for u in urls)


def test_cli(capsys):
    assert main(["uniformity", "--grid", "22,18;19,15", "--class", "P4"]) == 0
    out = capsys.readouterr().out
    assert '"mode": "uniformity_check"' in out
    assert main(["uniformity"]) == 1
    assert main(["uniformity", "--grid", "1,2", "--class", "M2"]) == 1
