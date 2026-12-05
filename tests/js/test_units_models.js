#!/usr/bin/env node
/* Unit conversion and model library tests (mirror tests/test_units.py and tests/test_models.py). */
"use strict";
var assert = require("assert");
var path = require("path");
var fs = require("fs");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));
var lib = require(path.join(__dirname, "..", "..", "docs", "models.js"));
var pylib = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "street_lighting_calculator", "data", "models.json"), "utf8"));

var n = 0;
function test(name, fn) { fn(); n += 1; }
function near(a, b, rel) { assert.ok(Math.abs(a - b) <= Math.abs(b) * (rel || 1e-9), a + " vs " + b); }

test("exact definitions", function () {
  near(slc.to_metric("length", 100, "imperial"), 30.48);
  near(slc.from_metric("length", 30.48, "imperial"), 100);
  near(slc.to_metric("area", 100, "imperial"), 9.290304);
  near(slc.to_metric("illuminance", 1, "imperial"), 10.7639104167, 1e-9);
  near(slc.to_metric("speed", 31, "imperial"), 49.889664);
});

test("identity and round trip", function () {
  ["length", "area", "illuminance", "speed"].forEach(function (q) {
    assert.strictEqual(slc.to_metric(q, 12.5, "metric"), 12.5);
    near(slc.from_metric(q, slc.to_metric(q, 12.5, "imperial"), "imperial"), 12.5);
  });
});

test("labels and errors", function () {
  assert.strictEqual(slc.unit_label("length", "imperial"), "ft");
  assert.strictEqual(slc.unit_label("illuminance", "metric"), "lx");
  assert.strictEqual(slc.unit_label("area", "imperial"), "ft2");
  assert.throws(function () { slc.unit_label("length", "feet"); }, /units must be one of/);
  assert.throws(function () { slc.to_metric("mass", 1, "metric"); }, /quantity must be one of/);
  assert.throws(function () { slc.to_metric("length", NaN, "imperial"); }, /finite number/);
  assert.throws(function () { slc.to_metric("length", "", "imperial"); }, /finite number/);
});

test("model library is identical in the Python package and the browser build", function () {
  assert.deepStrictEqual(lib, pylib);
});

test("filters, sorting and height rules match Python", function () {
  var codes = function (r) { return r.models.map(function (m) { return m.code; }); };
  assert.strictEqual(slc.suggest_models("road", 9).models[0].code, "LLD-SL21");
  assert.deepStrictEqual(codes(slc.suggest_models("P", 3)), ["LLD-GL23", "LLD-CY04"]);
  assert.deepStrictEqual(codes(slc.suggest_models("road", 18)).sort(), ["LLD-HM22", "LLD-HM24", "LLD-HM25"]);
  assert.deepStrictEqual(codes(slc.suggest_models("area")).sort(), ["LLD-HM22", "LLD-HM24", "LLD-HM25"]);
  assert.strictEqual(slc.list_models("conflict_area").length, slc.list_models("road").length);
  assert.strictEqual(slc.suggest_models("road", 9).note, slc.PRELIMINARY_LABEL);
});

test("bad input", function () {
  assert.throws(function () { slc.suggest_models("sky"); }, /application must be one of/);
  assert.throws(function () { slc.suggest_models("road", NaN); }, /positive number/);
  assert.throws(function () { slc.suggest_models("road", -3); }, /positive number/);
});

test("links are English langlide.com paths only", function () {
  lib.models.forEach(function (m) {
    assert.ok(/^https:\/\/langlide\.com\/en\/products\//.test(m.page_url));
    Object.keys(m.downloads).forEach(function (k) {
      assert.ok(m.downloads[k].indexOf("https://langlide.com/files/" + m.code + "/") === 0);
    });
  });
});

process.stdout.write("units/models: " + n + " passed\n");
