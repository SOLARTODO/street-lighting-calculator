#!/usr/bin/env node
/* Unit tests for JS-only helpers: shareable link state and input validation. */
"use strict";
var assert = require("assert");
var path = require("path");
var fs = require("fs");
var slc = require(path.join(__dirname, "..", "..", "docs", "calc.js"));

var n = 0;
function test(name, fn) { fn(); n += 1; }

test("encode is sorted and escaped", function () {
  var h = slc.encode_share_state({ tab: "space", fields: { "s-w": "7", "s-flux": "18000", "s-arr": "opposite" } });
  assert.strictEqual(h, "tab=space&s-arr=opposite&s-flux=18000&s-w=7");
});

test("round trip", function () {
  var st = { tab: "mast", fields: { "h-e": "20", "h-len": "120", "sug-area": "conflict_area" } };
  var back = slc.decode_share_state("#" + slc.encode_share_state(st));
  assert.deepStrictEqual(back, st);
});

test("decode drops unsafe keys and long values", function () {
  var st = slc.decode_share_state("#tab=space&__proto__=1&ONCLICK=x&s-w=" + "9".repeat(80) + "&s-e=15&bad");
  assert.deepStrictEqual(st, { tab: "space", fields: { "s-e": "15" } });
});

test("decode rejects bad tab and malformed escapes", function () {
  var st = slc.decode_share_state("tab=<script>&s-e=%E0%A4%A");
  assert.deepStrictEqual(st, { tab: null, fields: {} });
});

test("empty hash", function () {
  assert.deepStrictEqual(slc.decode_share_state(""), { tab: null, fields: {} });
});

test("NaN / empty input is rejected (v1.1.0 fix)", function () {
  assert.throws(function () { slc.average_illuminance(NaN, 0.48, 0.8, 32, 7, 1); }, /positive number/);
  assert.throws(function () { slc.suggest_product_categories("road", NaN); }, /positive number/);
});

test("version matches package", function () {
  var init = fs.readFileSync(path.join(__dirname, "..", "..", "street_lighting_calculator", "__init__.py"), "utf8");
  assert.ok(init.indexOf('__version__ = "' + slc.VERSION + '"') !== -1);
});

test("index.html loads calc.js instead of an inline copy", function () {
  var html = fs.readFileSync(path.join(__dirname, "..", "..", "docs", "index.html"), "utf8");
  assert.ok(html.indexOf('<script src="calc.js"></script>') !== -1);
  assert.ok(html.indexOf("function pyRound") === -1);
});

process.stdout.write("share/validation: " + n + " passed\n");
