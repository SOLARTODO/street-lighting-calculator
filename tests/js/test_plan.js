"use strict";
var assert = require("assert");
var path = require("path");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));
var n = 0;
function test(name, fn) { fn(); n += 1; }

test("pole counts per arrangement", function () {
  assert.strictEqual(slc.plan_poles(30, 7, "single_sided", 4).length, 5);
  assert.strictEqual(slc.plan_poles(30, 7, "opposite", 4).length, 10);
  assert.strictEqual(slc.plan_poles(30, 7, "staggered", 4).length, 9);
});

test("staggered bottom poles sit at half spacing", function () {
  var b = slc.plan_poles(30, 7, "staggered", 2).filter(function (p) { return p.side === "bottom"; }).map(function (p) { return p.x_m; });
  assert.deepStrictEqual(b, [15, 45]);
});

test("svg labels and circles", function () {
  var r = slc.layout_plan_svg(35, 10, 7, "opposite", 3);
  assert.strictEqual((r.svg.match(/<circle/g) || []).length, r.pole_count);
  assert.ok(r.svg.indexOf(slc.PRELIMINARY_LABEL) !== -1);
  assert.ok(r.svg.indexOf("SOLARTODO LIMITED") !== -1);
  assert.ok(r.svg.indexOf("solartodo.com") !== -1);
  assert.ok(!/price|USD|\$/i.test(r.svg));
});

test("validation", function () {
  assert.throws(function () { slc.layout_plan_svg(30, 10, 7, "single_sided", 0); }, /spans must be between/);
  assert.throws(function () { slc.layout_plan_svg(30, 10, 7, "single_sided", 2.5); }, /whole number/);
  assert.throws(function () { slc.layout_plan_svg(0, 10, 7); }, /spacing_m/);
  assert.throws(function () { slc.layout_plan_svg(30, 10, 7, "diag"); }, /arrangement must be one of/);
});

process.stdout.write("plan: " + n + " tests ok\n");
