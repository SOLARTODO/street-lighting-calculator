"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) {
  process.stdout.write("ui presets: skipped (jsdom not installed)\n");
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
function val(id) { return d.getElementById(id).value; }
function apply(id) {
  d.getElementById("preset-id").value = id;
  d.getElementById("btn-preset").click();
}

test("highway fills every panel (metric)", function () {
  apply("highway");
  assert.strictEqual(val("class-id"), "M2");
  assert.strictEqual(val("s-e"), "21.4");
  assert.strictEqual(val("s-w"), "21");
  assert.strictEqual(val("s-h"), "14");
  assert.strictEqual(val("s-arr"), "opposite");
  assert.strictEqual(val("l-w"), "21");
  assert.strictEqual(val("l-arr"), "opposite");
  assert.strictEqual(val("e-n"), "2");
  assert.strictEqual(val("s-ratio"), "3.5");
  var st = d.getElementById("preset-status").textContent;
  assert.ok(st.indexOf("Preliminary selection reference only; construction must follow project-issued construction drawings.") !== -1);
});

test("car park also fills the site fields", function () {
  apply("car_park");
  assert.strictEqual(val("h-len"), "60");
  assert.strictEqual(val("h-w"), "40");
  assert.strictEqual(val("h-per"), "2");
  assert.strictEqual(val("h-mf"), "0.75");
});

test("preset then calculate runs and shows the label", function () {
  apply("urban_arterial");
  d.getElementById("s-flux").value = "25000";
  d.getElementById("btn-space").click();
  var out = d.getElementById("out-space");
  assert.strictEqual(out.hidden, false);
  assert.ok(out.textContent.indexOf("Preliminary selection reference only") !== -1);
});

test("imperial: values are filled in ft / fc", function () {
  var sel = d.getElementById("units");
  sel.value = "imperial";
  sel.dispatchEvent(new w.Event("change"));
  apply("pathway");
  assert.strictEqual(val("s-w"), "9.843");
  assert.strictEqual(val("s-h"), "13.123");
  assert.strictEqual(val("s-e"), "0.4645");
  assert.strictEqual(d.getElementById("out-space").hidden, true);
});

process.stdout.write("ui presets: " + n + " tests ok\n");
