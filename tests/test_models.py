import json
import re
from pathlib import Path

import pytest

from street_lighting_calculator import (
    PRELIMINARY_LABEL, list_models, load_model_library, suggest_models,
)
from street_lighting_calculator.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
FILE_RE = re.compile(r"^https://langlide\.com/files/(LLD-[A-Z]{2}\d{2})/[a-z-]+\.(dxf|ies|ifc)$")
PAGE_RE = re.compile(r"^https://langlide\.com/en/products/[a-z0-9/-]+$")
BANNED = re.compile(r"price|usd|cny|rmb|eur|\$|€|¥|\bWp\b|\bWh\b|battery|storage", re.I)


def test_library_metadata():
    lib = load_model_library()
    assert lib["license"] == "CC BY 4.0"
    assert lib["publisher"] == "SOLARTODO LIMITED"
    assert lib["source"] == "https://langlide.com/ai/catalog.json"
    assert len(lib["models"]) >= 10


def test_every_link_is_english_langlide_and_matches_model():
    for m in load_model_library()["models"]:
        assert PAGE_RE.match(m["page_url"]), m["page_url"]
        assert m["downloads"], m["code"]
        for key, url in m["downloads"].items():
            hit = FILE_RE.match(url)
            assert hit and hit.group(1) == m["code"], url
            ext = {"cad_outline_dxf": "dxf", "cad_anchor_dxf": "dxf", "ies": "ies", "ifc": "ifc"}[key]
            assert url.endswith("." + ext)


def test_no_commercial_or_energy_fields():
    text = json.dumps(load_model_library()["models"])
    assert not BANNED.search(text), BANNED.search(text)
    allowed = {"code", "name", "category", "application", "power_mode", "mounting_height_m",
               "luminous_efficacy_lm_per_w", "distribution", "beam_deg", "ulor_pct", "cri",
               "page_url", "downloads"}
    for m in load_model_library()["models"]:
        assert set(m) == allowed


def test_python_and_browser_data_are_identical():
    js = (ROOT / "docs" / "models.js").read_text(encoding="utf-8")
    body = js[js.index("var data = ") + len("var data = "): js.index(";\n  if (typeof module")]
    assert json.loads(body) == load_model_library()


def test_application_filters():
    assert {m["application"] for m in list_models("pedestrian")} == {"pedestrian"}
    assert {m["code"] for m in list_models("area")} == {"LLD-HM22", "LLD-HM24", "LLD-HM25"}
    assert {m["code"] for m in list_models("conflict_area")} == {m["code"] for m in list_models("road")}
    assert len(list_models()) == len(load_model_library()["models"])


def test_height_sorting_and_rules():
    r = suggest_models("road", 9)
    assert r["models"][0]["code"] == "LLD-SL21"
    assert [m["code"] for m in suggest_models("P", 3)["models"]] == ["LLD-GL23", "LLD-CY04"]
    assert {m["code"] for m in suggest_models("road", 18)["models"]} == {"LLD-HM22", "LLD-HM24", "LLD-HM25"}
    assert {m["application"] for m in suggest_models("pedestrian", 8)["models"]} == {"road"}
    assert r["note"] == PRELIMINARY_LABEL


def test_bad_input():
    with pytest.raises(ValueError):
        suggest_models("sky")
    with pytest.raises(ValueError):
        suggest_models("road", float("nan"))
    with pytest.raises(ValueError):
        suggest_models("road", -3)


def test_cli_models(capsys):
    assert main(["models", "area"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert [m["code"] for m in out["models"]] == ["LLD-HM22", "LLD-HM24", "LLD-HM25"]
    assert main(["--units", "imperial", "models", "road", "--height", "30"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["mounting_height_m"] == pytest.approx(9.144)
    assert out["mounting_height_ft"] == pytest.approx(30)
