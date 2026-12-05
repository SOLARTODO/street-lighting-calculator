#!/usr/bin/env node
/* UI smoke test for the export buttons (needs jsdom; skipped when absent). */
"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) {
  process.stdout.write("ui export: skipped (jsdom not installed)\n");
  process.exit(0);
}
var docs = path.join(__dirname, "..", "..", "docs");
var html = fs.readFileSync(path.join(docs, "index.html"), "utf8");
var dom = new JSDOM(html, { runScripts: "outside-only" });
var w = dom.window;
w.eval(fs.readFileSync(path.join(docs, "models.js"), "utf8"));
w.eval(fs.readFileSync(path.join(docs, "calc.js"), "utf8"));
w.eval(html.split("<script>")[1].split("</script>")[0]);
var d = w.document;
var saved = [];
w.URL.createObjectURL = function (b) { saved.push(b); return "blob:x"; };
w.HTMLAnchorElement.prototype.click = function () { saved.push(this.download); };
var csv = d.getElementById("btn-export-csv");
var json = d.getElementById("btn-export-json");
assert.ok(csv.disabled && json.disabled, "disabled before any result");
d.getElementById("btn-layout").click();
assert.ok(!csv.disabled && !json.disabled, "enabled after a result");
csv.click();
assert.ok(saved.some(function (x) { return typeof x === "string" && /^street-lighting-.*-metric\.csv$/.test(x); }), "csv file name: " + saved);
json.click();
assert.ok(saved.some(function (x) { return typeof x === "string" && /\.json$/.test(x); }));
var sel = d.getElementById("units");
sel.value = "imperial";
sel.dispatchEvent(new w.Event("change"));
assert.ok(csv.disabled && json.disabled, "disabled after unit change");
process.stdout.write("ui export: 4 passed\n");
