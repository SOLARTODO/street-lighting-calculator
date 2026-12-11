"use strict";
var assert = require("assert"), slc = require("../../docs/calc.js"), n = 0;
function eq(a, b) { assert.ok(Math.abs(a - b) < 1e-12, a + " vs " + b); n += 1; }
function throwsLike(fn, re) { assert.throws(fn, re); n += 1; }
var G = [[22, 18, 20], [19, 15, 17], [21, 16, 19]];
var r = slc.uniformity_check({ grid: G });
eq(r.e_avg_lx, 167 / 9); eq(r.overall_uniformity_uo, 15 / (167 / 9)); eq(r.min_over_max, 15 / 22);
assert.strictEqual(r.points, 9); assert.deepStrictEqual(r.lowest_point, { row: 2, column: 2 }); n += 2;
assert.strictEqual(r.all_checks_pass, null); n += 1;
var c = slc.uniformity_check(G, "P4");
assert.strictEqual(c.all_checks_pass, true); assert.strictEqual(c.checks.length, 3); n += 2;
assert.strictEqual(slc.uniformity_check({ grid: G, uo_target: 0.9 }).all_checks_pass, false); n += 1;
assert.deepStrictEqual(slc.parse_grid("1, 2;3\n4 5 6\r\n\n"), [[1, 2, 3], [4, 5, 6]]); n += 1;
eq(slc.uniformity_check({ grid: "10 20\n30 40" }).e_avg_lx, 25);
throwsLike(function () { slc.uniformity_check({ grid: [] }); }, /at least one row/);
throwsLike(function () { slc.uniformity_check({ grid: [[1, 2], [3]] }); }, /same number/);
throwsLike(function () { slc.uniformity_check({ grid: [[1, -2]] }); }, /zero or positive/);
throwsLike(function () { slc.uniformity_check({ grid: G, class_id: "M3" }); }, /luminance based/);
throwsLike(function () { slc.parse_grid("1, x"); }, /numbers/);
assert.strictEqual(r.preliminary_note, slc.PRELIMINARY_LABEL); n += 1;
process.stdout.write("uniformity: " + n + " tests passed\n");
