/* UI test for the Courtyard / pathway tab (v1.6.0), needs jsdom. */
"use strict";
var assert = require("assert"), fs = require("fs"), path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) { process.stdout.write("ui courtyard: skipped (jsdom not installed)\n"); process.exit(0); }
var root = path.resolve(__dirname, "..", "..");
var dir = path.join(root, process.env.SLC_UI_DIR || "docs");
var html = fs.readFileSync(path.join(dir, "index.html"), "utf8");
var dom = new JSDOM(html, { runScripts: "outside-only", url: "https://example.test/" });
var w = dom.window, d = w.document, n = 0;
if (/<script src=/.test(html)) {
  w.eval(fs.readFileSync(path.join(dir, "calc.js"), "utf8"));
}
html.split(/<script>/).slice(1).forEach(function (s) {
  var code = s.split("</script>")[0];
  if (/src=/.test(s.split(">")[0])) { return; }
  w.eval(code);
});
function ok(c, m) { assert.ok(c, m); n++; }
function set(id, v) { d.getElementById(id).value = v; }
function out() { return d.getElementById("out-courtyard").textContent; }

ok(d.getElementById("tab-courtyard"), "courtyard tab exists");
d.getElementById("tab-courtyard").click();
ok(d.getElementById("tab-courtyard").getAttribute("aria-selected") === "true", "tab selected");
ok(!d.getElementById("panel-courtyard").hidden, "panel visible");
set("cy-class", "P4"); set("cy-e", ""); set("cy-w", "3"); set("cy-h", "4"); set("cy-flux", "4500");
set("cy-uf", "0.4"); set("cy-mf", "0.8"); set("cy-layout", "staggered"); set("cy-len", "100"); set("cy-ratio", "4");
d.getElementById("btn-courtyard").click();
ok(/Recommended spacing16\.00 m/.test(out()), "recommended spacing 16 m");
ok(/13\s+\(7 side A \+ 6 side B\)/.test(out()), "staggered pole count 13");
ok(/planning practice, user-editable/.test(out()), "S/H label");
ok(/P4 maintained average illuminance/.test(out()), "target source");
var hrefs = Array.prototype.map.call(d.querySelectorAll("#out-courtyard a"), function (a) { return a.getAttribute("href"); });
ok(hrefs.indexOf("https://mall.solartodo.com/c/solar-courtyard-light") >= 0, "courtyard category link");
ok(hrefs.indexOf("https://solartodo.com/guides/smart-streetlight-engineering-guide") >= 0, "engineering guide link");
ok(hrefs.some(function (u) { return u.indexOf("smart-streetlight-8m-campus-park") >= 0; }), "example product link");
ok(hrefs.every(function (u) { return /^https:\/\/(mall\.)?solartodo\.com\//.test(u); }), "solartodo links only");
ok(!d.getElementById("btn-export-csv").disabled, "export enabled");
// user target overrides class
set("cy-e", "10"); set("cy-layout", "single_sided");
d.getElementById("btn-courtyard").click();
ok(/user target E_avg/.test(out()), "user target used");
ok(/7\s+\(7 on one side\)/.test(out()), "single side pole count: " + out());
// imperial
var units = d.getElementById("units"); units.value = "imperial"; units.dispatchEvent(new w.Event("change"));
d.getElementById("tab-courtyard").click();
d.getElementById("btn-courtyard").click();
ok(/ ft/.test(out()) && / fc/.test(out()), "imperial units shown");
// share link
d.getElementById("btn-share").click();
ok(/tab=courtyard/.test(w.location.hash), "share link stores courtyard tab: " + w.location.hash);
ok(/Preliminary selection reference only; construction must follow project-issued construction drawings\./.test(d.getElementById("out-courtyard").textContent), "disclaimer");
process.stdout.write("ui courtyard tests: " + n + " passed\n");
