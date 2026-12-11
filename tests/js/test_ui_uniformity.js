/* UI test for the Uniformity check tab (v2.2.0), needs jsdom. */
"use strict";
var assert = require("assert"), fs = require("fs"), path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) { process.stdout.write("ui uniformity: skipped (jsdom not installed)\n"); process.exit(0); }
var root = path.resolve(__dirname, "..", "..");
var dir = path.join(root, process.env.SLC_UI_DIR || "docs");
var html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
var dom = new JSDOM(html, { runScripts: "outside-only", url: "https://example.test/" });
var w = dom.window, d = w.document, n = 0;
if (/<script src=/.test(html)) { w.eval(fs.readFileSync(path.join(dir, "calc.js"), "utf8")); }
html.split(/<script>/).slice(1).forEach(function (s) {
  if (/src=/.test(s.split(">")[0])) { return; }
  w.eval(s.split("</script>")[0]);
});
function ok(c, m) { assert.ok(c, m); n++; }
function out() { return d.getElementById("out-uniformity").textContent; }
ok(d.getElementById("tab-uniformity"), "tab exists");
d.getElementById("tab-uniformity").click();
ok(!d.getElementById("panel-uniformity").hidden, "panel visible");
d.getElementById("btn-uniformity").click();
ok(/Overall uniformity Uo = E_min \/ E_avg0\.\d{3}/.test(out()), "Uo shown: " + out());
ok(/Check E_avg >= 5\.0 lxPASS/.test(out()), "P4 E_avg check");
ok(/All checks pass/.test(out()), "overall pass");
ok(/Preliminary selection reference only; construction must follow project-issued construction drawings\./.test(out()), "label");
var hrefs = Array.prototype.map.call(d.querySelectorAll("#out-uniformity a"), function (a) { return a.getAttribute("href"); });
ok(hrefs.length > 0 && hrefs.every(function (u) { return /^https:\/\/(mall\.)?solartodo\.com\//.test(u); }), "solartodo links only");
ok(!/price|\$|€|USD/i.test(out().replace(/no prices/gi, "")), "no prices");
d.getElementById("un-uo").value = "0.95";
d.getElementById("btn-uniformity").click();
ok(/FAIL/.test(out()) && /At least one check fails/.test(out()), "fail shown");
d.getElementById("un-grid").value = "1,2\n3";
d.getElementById("btn-uniformity").click();
ok(/same number/.test(out()), "error shown");
d.getElementById("un-grid").value = "10 12\n11 9";
d.getElementById("btn-share").click();
ok(/tab=uniformity/.test(w.location.hash), "share tab: " + w.location.hash);
process.stdout.write("ui uniformity tests: " + n + " passed\n");
