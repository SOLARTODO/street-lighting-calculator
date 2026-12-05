#!/usr/bin/env node
/* CSV / JSON export tests (mirror tests/test_export.py). */
"use strict";
var assert = require("assert");
var path = require("path");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));
var n = 0;
function test(name, fn) { fn(); n += 1; }
var rows = [["Average illuminance", "30.857 lx"], ["Formula", "E = a, \"b\""], ["Note", "=SUM(A1)"], ["Delta", "-4"]];

test("json envelope", function () {
  var d = JSON.parse(slc.export_json(rows, { command: "illum", units: "imperial" }));
  assert.strictEqual(d.tool, "street-lighting-calculator");
  assert.strictEqual(d.version, "1.3.0");
  assert.strictEqual(d.publisher, "SOLARTODO LIMITED");
  assert.deepStrictEqual(d.sources, ["https://solartodo.com", "https://langlide.com/en/"]);
  assert.strictEqual(d.units, "imperial");
  assert.strictEqual(d.result.length, 4);
  assert.strictEqual(d.result[0].field, "Average illuminance");
  assert.strictEqual(d.preliminary_note, "Preliminary selection reference only; construction must follow project-issued construction drawings.");
});

test("csv quoting, formula guard, label", function () {
  var t = slc.export_csv(rows, { command: "illum" });
  var lines = t.split("\r\n");
  assert.strictEqual(lines[0], "field,value");
  assert.ok(t.indexOf('result.Formula,"E = a, ""b"""') !== -1);
  assert.ok(t.indexOf("result.Note,'=SUM(A1)") !== -1);
  assert.ok(t.indexOf("result.Delta,-4") !== -1);
  assert.ok(t.indexOf("units,metric") !== -1);
  assert.ok(t.indexOf("Preliminary selection reference only; construction must follow project-issued construction drawings.") !== -1);
});

process.stdout.write("export: " + n + " tests passed\n");
