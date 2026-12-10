"""Check suggest_product_categories output against docs/schema (no extra deps)."""

import json
import re
from pathlib import Path

from street_lighting_calculator import PRODUCT_CATEGORIES, suggest_product_categories

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "docs" / "schema" / "product-categories.schema.json").read_text()
)


def check(result):
    assert set(result) == set(SCHEMA["required"])
    assert result["application"] in SCHEMA["properties"]["application"]["enum"]
    item = SCHEMA["properties"]["matches"]["items"]
    pattern = re.compile(item["properties"]["url"]["pattern"])
    assert len(result["matches"]) >= 1
    for m in result["matches"]:
        assert set(m) == set(item["required"])
        assert m["category_id"] in item["properties"]["category_id"]["enum"]
        assert pattern.match(m["url"])
    for key in ("engineering_guides", "example_products"):
        sub = SCHEMA["properties"][key]["items"]
        pat = re.compile(sub["properties"]["url"]["pattern"])
        for g in result[key]:
            assert set(g) == set(sub["required"])
            assert pat.match(g["url"])


def test_schema_enum_matches_catalogue():
    enum = SCHEMA["properties"]["matches"]["items"]["properties"]["category_id"]["enum"]
    assert sorted(enum) == sorted(PRODUCT_CATEGORIES)


def test_outputs_conform():
    for app in ("road", "conflict_area", "pedestrian", "area", "M", "C", "P"):
        for h in (None, 3, 4.5, 6, 10, 12.5, 15, 25):
            check(suggest_product_categories(app, h))
