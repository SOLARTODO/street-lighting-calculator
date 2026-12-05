import csv
import io
import json

import pytest

from street_lighting_calculator import (
    __version__,
    average_illuminance,
    export_text,
    to_csv,
    to_json,
)
from street_lighting_calculator.__main__ import main
from street_lighting_calculator.export import flatten
from street_lighting_calculator.models import PRELIMINARY_LABEL

RES = average_illuminance(18000, 0.48, 0.8, 32, 7, 1).as_dict()


def test_version():
    assert __version__ == "1.3.0"


def test_json_envelope():
    doc = json.loads(to_json(RES, "illuminance", "metric"))
    assert doc["tool"] == "street-lighting-calculator"
    assert doc["version"] == "1.3.0"
    assert doc["publisher"] == "SOLARTODO LIMITED"
    assert doc["sources"] == ["https://solartodo.com", "https://langlide.com/en/"]
    assert doc["result"] == RES
    assert doc["preliminary_note"] == PRELIMINARY_LABEL


def test_csv_rows_and_label():
    rows = list(csv.reader(io.StringIO(to_csv(RES, "illuminance"))))
    assert rows[0] == ["field", "value"]
    d = dict(rows[1:])
    assert d["result.average_illuminance_lx"] == repr(RES["average_illuminance_lx"])
    assert d["publisher"] == "SOLARTODO LIMITED"
    assert d["preliminary_note"] == PRELIMINARY_LABEL
    assert float(d["result.area_m2"]) == 224.0


def test_flatten_nested_and_empty():
    out = flatten({"a": {"b": 1}, "c": [1, {"d": 2}], "e": []})
    assert out == [("a.b", 1), ("c[0]", 1), ("c[1].d", 2), ("e", "")]


def test_csv_formula_guard_and_numbers():
    text = to_csv({"x": "=1+1", "y": "-5", "z": "@cmd", "n": -3.5, "t": None, "ok": True})
    d = dict(list(csv.reader(io.StringIO(text)))[1:])
    assert d["result.x"] == "'=1+1"
    assert d["result.y"] == "-5"
    assert d["result.z"] == "'@cmd"
    assert d["result.n"] == "-3.5"
    assert d["result.t"] == ""
    assert d["result.ok"] == "true"


def test_bad_format_and_units():
    with pytest.raises(ValueError):
        export_text(RES, "xml")
    with pytest.raises(ValueError):
        to_json(RES, units="furlong")


def test_cli_format_csv_stdout(capsys):
    assert main(["--format", "csv", "illuminance", "--flux", "18000", "--uf", "0.48",
                 "--mf", "0.8", "--spacing", "32", "--width", "7"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("field,value")
    assert PRELIMINARY_LABEL in out


def test_cli_output_file_imperial(tmp_path, capsys):
    f = tmp_path / "r.json"
    assert main(["--units", "imperial", "-o", str(f), "layout", "--spacing", "105",
                 "--height", "33", "--width", "23"]) == 0
    doc = json.loads(f.read_text(encoding="utf-8"))
    assert doc["units"] == "imperial" and doc["command"] == "layout"
    assert doc["preliminary_note"] == PRELIMINARY_LABEL
    assert "spacing_ft" in json.dumps(doc["result"])


def test_cli_default_unchanged(capsys):
    assert main(["layout", "--spacing", "32", "--height", "10", "--width", "7"]) == 0
    doc = json.loads(capsys.readouterr().out)
    assert "tool" not in doc and doc["preliminary_note"] == PRELIMINARY_LABEL


def test_cli_unwritable_output(tmp_path, capsys):
    assert main(["-o", str(tmp_path / "no" / "x.json"), "list-classes"]) == 1
