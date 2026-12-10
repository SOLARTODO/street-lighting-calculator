import json
import re
import shutil
import subprocess
from pathlib import Path
from xml.dom import minidom

import pytest

from street_lighting_calculator import layout_plan_svg, plan_poles
from street_lighting_calculator.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    (35, 10, 7, "single_sided", 4),
    (35, 10, 7, "staggered", 4),
    (30, 10, 14, "opposite", 3),
    (42, 12, 21, "opposite", 6),
    (18, 6, 4.5, "staggered", 1),
]


def test_pole_counts():
    assert len(plan_poles(30, 7, "single_sided", 4)) == 5
    assert len(plan_poles(30, 7, "opposite", 4)) == 10
    assert len(plan_poles(30, 7, "staggered", 4)) == 9


def test_staggered_offset_half_spacing():
    poles = plan_poles(30, 7, "staggered", 2)
    bottoms = [p["x_m"] for p in poles if p["side"] == "bottom"]
    assert bottoms == [15.0, 45.0]
    assert [p["x_m"] for p in poles if p["side"] == "top"] == [0.0, 30.0, 60.0]


def test_opposite_same_stations():
    poles = plan_poles(25, 10, "opposite", 3)
    top = [p["x_m"] for p in poles if p["side"] == "top"]
    bottom = [p["x_m"] for p in poles if p["side"] == "bottom"]
    assert top == bottom == [0.0, 25.0, 50.0, 75.0]


@pytest.mark.parametrize("case", CASES)
def test_svg_is_valid_xml_with_labels(case):
    r = layout_plan_svg(*case)
    doc = minidom.parseString(r["svg"])
    assert doc.documentElement.tagName == "svg"
    assert r["svg"].count("<circle") == r["pole_count"]
    assert "Preliminary selection reference only; construction must follow project-issued construction drawings." in r["svg"]
    assert "SOLARTODO LIMITED" in r["svg"] and "solartodo.com" in r["svg"]
    assert not re.search(r"[$€£\u00a5]|USD|price", r["svg"], re.I)


def test_validation():
    with pytest.raises(ValueError):
        layout_plan_svg(30, 10, 7, "single_sided", 0)
    with pytest.raises(ValueError):
        layout_plan_svg(30, 10, 7, "single_sided", 21)
    with pytest.raises(ValueError):
        layout_plan_svg(30, 10, 7, "single_sided", 2.5)
    with pytest.raises(ValueError):
        layout_plan_svg(-1, 10, 7)
    with pytest.raises(ValueError):
        layout_plan_svg(30, 10, 7, "diagonal")


def test_cli_writes_file(tmp_path):
    out = tmp_path / "plan.svg"
    rc = main(["-o", str(out), "plan-svg", "--spacing", "35", "--height", "10", "--width", "7", "--arrangement", "staggered"])
    assert rc == 0
    assert out.read_text(encoding="utf-8").startswith("<svg")


def test_cli_imperial_inputs_converted(capsys):
    rc = main(["--units", "imperial", "plan-svg", "--spacing", "114.8294", "--height", "32.8084", "--width", "22.9659", "--arrangement", "single_sided"])
    assert rc == 0
    assert "S = 35.0 m" in capsys.readouterr().out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_python_and_js_svg_identical():
    script = "var s=require('./docs/calc.js');var c=%s;console.log(JSON.stringify(c.map(function(a){var r=s.layout_plan_svg.apply(null,a);return [r.svg,r.pole_count,r.scale_px_per_m];})));" % json.dumps(CASES)
    out = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    js = json.loads(out)
    for case, (svg, count, scale) in zip(CASES, js):
        py = layout_plan_svg(*case)
        assert svg == py["svg"]
        assert count == py["pole_count"]
        assert scale == py["scale_px_per_m"]
