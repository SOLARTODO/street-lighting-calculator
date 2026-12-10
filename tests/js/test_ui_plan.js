"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) {
  process.stdout.write("ui plan: skipped (jsdom not installed)\n");
  process.exit(0);
}
var docs = path.join(__dirname, "..", "..", "docs");
var html = fs.readFileSync(path.join(docs, "index.html"), "utf8");
var dom = new JSDOM(html, { runScripts: "outside-only" });
var w = dom.window;
w.eval(fs.readFileSync(path.join(docs, "calc.js"), "utf8"));
w.eval(html.split("<script>")[1].split("</script>")[0]);
var d = w.document;
var n = 0;
function test(name, fn) { fn(); n += 1; }

test("draw plan view renders an svg and enables download", function () {
  d.getElementById("l-arr").value = "staggered";
  d.getElementById("btn-plan").click();
  var out = d.getElementById("out-plan");
  assert.strictEqual(out.hidden, false);
  assert.ok(out.querySelector("svg"));
  assert.strictEqual(out.querySelectorAll("circle").length, 9);
  assert.ok(out.textContent.indexOf("Preliminary selection reference only") !== -1);
  assert.strictEqual(d.getElementById("btn-plan-dl").disabled, false);
});

test("imperial inputs still draw metric geometry", function () {
  var sel = d.getElementById("units");
  sel.value = "imperial";
  sel.dispatchEvent(new w.Event("change"));
  d.getElementById("btn-plan").click();
  assert.ok(d.getElementById("out-plan").textContent.indexOf("S = 32.0 m") !== -1);
});

test("bad spans shows an error", function () {
  d.getElementById("l-spans").value = "0";
  d.getElementById("btn-plan").click();
  assert.strictEqual(d.getElementById("out-plan").className, "result error");
});

process.stdout.write("ui plan: " + n + " tests ok\n");
