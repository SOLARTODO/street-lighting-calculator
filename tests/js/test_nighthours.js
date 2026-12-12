"use strict";
var assert = require("assert"), slc = require("../../docs/calc.js"), n = 0;
function near(a, b, t) { assert.ok(Math.abs(a - b) <= t, a + " vs " + b); n += 1; }
var r = slc.night_hours({ latitude_deg: 40 });
near(r.months[11].night_hours, 14.66, 0.05); near(r.months[5].night_hours, 9.0, 0.05);
assert.strictEqual(r.longest_month.name, "Dec"); assert.strictEqual(r.shortest_month.name, "Jun"); n += 2;
near(r.annual_mean_night_hours, 11.84, 0.01);
near(slc.night_hours(0).annual_mean_night_hours, 11.884, 0.01);
var a = slc.night_hours(35, "sunset").annual_mean_night_hours, b = slc.night_hours(35, "civil").annual_mean_night_hours, c = slc.night_hours(35, "nautical").annual_mean_night_hours;
assert.ok(a > b && b > c); n += 1;
var m = slc.night_hours(35, "civil", 6);
assert.strictEqual(m.selected_month.name, "Jun"); near(m.suggested_dimming_night_hours, m.selected_month.night_hours, 0.006);
assert.ok(slc.night_hours(66, "nautical").months.some(function (x) { return x.night_hours === 0; })); n += 1;
[70, -67, "x", null].forEach(function (v) { assert.throws(function () { slc.night_hours(v); }, /latitude_deg/); n += 1; });
assert.throws(function () { slc.night_hours(10, "moonlight"); }, /threshold/); n += 1;
[0, 13, 1.5, true].forEach(function (v) { assert.throws(function () { slc.night_hours(10, "sunset", v); }, /month/); n += 1; });
assert.strictEqual(r.preliminary_note, slc.PRELIMINARY_LABEL); n += 1;
process.stdout.write("nighthours: " + n + " tests passed\n");
