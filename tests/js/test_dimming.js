#!/usr/bin/env node
/* JS-side checks for the dimming energy estimate (v2.1.0): validation messages match Python. */
"use strict";
var assert = require("assert");
var path = require("path");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));
var n = 0;
function throwsLike(opts, re) { assert.throws(function () { slc.dimming_energy(opts); }, re); n += 1; }

throwsLike({ luminaire_power_w: 0, poles: 1, preset: "full_night", night_hours: 12 }, /luminaire_power_w must be a positive number/);
throwsLike({ luminaire_power_w: 60, poles: 1.5, preset: "full_night", night_hours: 12 }, /whole numbers/);
throwsLike({ luminaire_power_w: 60, poles: 1 }, /at least one schedule block/);
throwsLike({ luminaire_power_w: 60, poles: 1, preset: "midnight_50" }, /night_hours/);
throwsLike({ luminaire_power_w: 60, poles: 1, preset: "midnight_50", night_hours: 12, blocks: [[12, 100]] }, /not both/);
throwsLike({ luminaire_power_w: 60, poles: 1, blocks: [[12, 120]] }, /between 0 and 100/);
throwsLike({ luminaire_power_w: 60, poles: 1, blocks: [[20, 100], [6, 50]] }, /a night cannot exceed 24 h/);
throwsLike({ luminaire_power_w: 60, poles: 1, blocks: [[6, 100], [5, 50]], night_hours: 12 }, /make them equal/);
throwsLike({ luminaire_power_w: 60, poles: 1, blocks: [[12, 50]], motion_boost_pct: 100 }, /needs both/);
throwsLike({ luminaire_power_w: 60, poles: 1, preset: "dusk", night_hours: 10 }, /preset must be one of/);
throwsLike({ luminaire_power_w: 60, poles: 1, preset: "full_night", night_hours: 12, nights_per_year: 400 }, /366/);

var r = slc.dimming_energy({ luminaire_power_w: 60, poles: 50, preset: "midnight_50", night_hours: 12 });
assert.strictEqual(r.emissions, null); n += 1;
assert.ok(Math.abs(r.saving_pct - 25) < 1e-9); n += 1;
assert.strictEqual(r.preliminary_note, slc.PRELIMINARY_LABEL); n += 1;
process.stdout.write("dimming: " + n + " tests passed\n");
