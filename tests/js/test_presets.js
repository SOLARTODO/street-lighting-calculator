"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));
var n = 0;
function test(name, fn) { fn(); n += 1; }

test("five presets, ids and errors", function () {
  var ids = slc.list_presets().map(function (p) { return p.preset_id; });
  assert.deepStrictEqual(ids, ["residential_street", "urban_arterial", "highway", "car_park", "pathway"]);
  assert.strictEqual(slc.get_preset("Urban-Arterial").preset_id, "urban_arterial");
  assert.throws(function () { slc.get_preset("motorway"); }, /preset_id must be one of/);
});

test("target E_avg follows the class table", function () {
  slc.list_presets().forEach(function (p) {
    var c = slc.get_lighting_class(p.class_id);
    assert.strictEqual(p.target_e_avg_lx, slc.pyRound(c.approximate_illuminance_lx, 1));
    assert.strictEqual(p.luminaires_per_span, slc.luminaires_per_span_for(p.arrangement));
  });
});

test("geometry passes the layout check at the S/H cap", function () {
  slc.list_presets().forEach(function (p) {
    var chk = slc.check_layout(p.mounting_height_m * p.max_s_over_h, p.mounting_height_m, p.width_m, p.arrangement);
    assert.deepStrictEqual(chk.flags, []);
    assert.strictEqual(chk.ok_for_preliminary_use, true);
  });
});

test("plan binding constraint and bad flux", function () {
  assert.strictEqual(slc.preset_plan("highway", 35000).spacing.binding_constraint, "spacing_to_height");
  assert.strictEqual(slc.preset_plan("highway", 8000).spacing.binding_constraint, "average_illuminance");
  assert.throws(function () { slc.preset_plan("pathway", NaN); }, /positive number/);
  assert.strictEqual(slc.preset_plan("pathway", 2500).preliminary_note, slc.PRELIMINARY_LABEL);
});

test("no commercial words", function () {
  var t = JSON.stringify(slc.list_presets()).toLowerCase();
  ["price", "cost", "usd", "battery", "kwh"].forEach(function (w) { assert.strictEqual(t.indexOf(w), -1); });
});

process.stdout.write("presets: " + n + " tests ok\n");
