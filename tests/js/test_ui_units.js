#!/usr/bin/env node
/* UI smoke test for the unit switch and model library (needs jsdom; skipped when absent).
 * Run: npm i jsdom && node tests/js/test_ui_units.js */
"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) {
  process.stdout.write("ui units: skipped (jsdom not installed)\n");
  process.exit(0);
}
var docs = path.join(__dirname, "..", "..", "docs");
var html = fs.readFileSync(path.join(docs, "index.html"), "utf8");
var dom = new JSDOM(html, { runScripts: "outside-only" });
var w = dom.window;
w.eval(fs.readFileSync(path.join(docs, "models.js"), "utf8"));
w.eval(fs.readFileSync(path.join(docs, "calc.js"), "utf8"));
var inline = html.split("<script>")[1].split("</script>")[0];
w.eval(inline);
var d = w.document;
var n = 0;
function test(name, fn) { fn(); n += 1; }
function val(id) { return d.getElementById(id).value; }
function setUnits(u) {
  var sel = d.getElementById("units");
  sel.value = u;
  sel.dispatchEvent(new w.Event("change"));
}

test("metric result and preliminary label", function () {
  d.getElementById("btn-layout").click();
  var out = d.getElementById("out-layout").innerHTML;
  assert.ok(out.indexOf("Preliminary selection reference only; construction must follow project-issued construction drawings.") !== -1);
  assert.ok(out.indexOf("LLD-") !== -1, "model list shown");
  assert.ok(out.indexOf("https://langlide.com/en/products/") !== -1);
  assert.ok(out.indexOf("optics.ies") !== -1 && out.indexOf("model-bim.ifc") !== -1 && out.indexOf(".dxf") !== -1);
});

test("switching to imperial converts inputs and labels", function () {
  setUnits("imperial");
  assert.strictEqual(val("l-s"), "104.987");
  assert.strictEqual(val("l-h"), "32.808");
  assert.strictEqual(d.querySelector("#panel-layout span.u").textContent, "ft");
  assert.strictEqual(d.getElementById("out-layout").hidden, true);
});

test("imperial calculation equals metric calculation", function () {
  d.getElementById("btn-layout").click();
  var imp = d.getElementById("out-layout").textContent;
  assert.ok(imp.indexOf("S/H") !== -1);
  assert.ok(/3\.20/.test(imp), "S/H unchanged by units: " + imp.slice(0, 200));
});

test("illuminance in footcandles and back to lux", function () {
  assert.strictEqual(val("s-e"), "1.3935");
  setUnits("metric");
  assert.strictEqual(val("s-e"), "15");
  assert.strictEqual(val("l-s"), "32");
  assert.strictEqual(val("l-h"), "10");
});

test("spacing result carries the unit label", function () {
  setUnits("imperial");
  d.getElementById("btn-space").click();
  var t = d.getElementById("out-space").textContent;
  assert.ok(/Recommended spacing[^]*? ft/.test(t), t.slice(0, 400));
  assert.ok(/ fc/.test(t));
  setUnits("metric");
});

process.stdout.write("ui units: " + n + " passed\n");
