#!/usr/bin/env node
/* Unit conversion and SOLARTODO guide/example-product tests (mirror tests/test_units.py and tests/test_products.py). */
"use strict";
var assert = require("assert");
var path = require("path");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));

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

test("guides and example products are SOLARTODO pages only", function () {
  var urls = [];
  ["road", "conflict_area", "pedestrian", "area"].forEach(function (a) {
    slc.engineering_guides(a).forEach(function (g) { urls.push(g.url); });
    slc.example_products(a).forEach(function (p) { urls.push(p.url); });
  });
  assert.ok(urls.length > 5);
  urls.forEach(function (u) { assert.ok(/^https:\/\/solartodo\.com\//.test(u), u); });
  assert.deepStrictEqual(slc.example_products("road", 16), []);
  assert.deepStrictEqual(slc.example_products("area"), []);
  assert.strictEqual(typeof slc.suggest_models, "undefined");
});

test("bad input", function () {
  assert.throws(function () { slc.example_products("sky"); }, /application must be one of/);
  assert.throws(function () { slc.example_products("road", NaN); }, /positive number/);
  assert.throws(function () { slc.example_products("road", -3); }, /positive number/);
});

process.stdout.write("units/guides: " + n + " passed\n");
