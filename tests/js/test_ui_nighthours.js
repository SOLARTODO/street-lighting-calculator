/* UI test for the Night hours tab (v2.3.0), needs jsdom. */
"use strict";
var assert = require("assert"), fs = require("fs"), path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) { process.stdout.write("ui nighthours: skipped (jsdom not installed)\n"); process.exit(0); }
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
function out() { return d.getElementById("out-nighthours").textContent; }
ok(d.getElementById("tab-nighthours"), "tab exists");
d.getElementById("tab-nighthours").click();
ok(!d.getElementById("panel-nighthours").hidden, "panel visible");
d.getElementById("btn-nighthours").click();
ok(/Annual mean per night11\.\d\d h/.test(out()), "annual mean: " + out());
ok(/Dec \(31 nights\)14\.\d\d h per night/.test(out()), "December row");
ok(/Preliminary selection reference only; construction must follow project-issued construction drawings\./.test(out()), "label");
var hrefs = Array.prototype.map.call(d.querySelectorAll("#out-nighthours a"), function (a) { return a.getAttribute("href"); });
ok(hrefs.length > 0 && hrefs.every(function (u) { return /^https:\/\/(mall\.)?solartodo\.com\//.test(u); }), "solartodo links only");
ok(!/price|\$|€|USD/i.test(out().replace(/no prices/gi, "")), "no prices");
d.getElementById("nh-month").value = "12";
d.getElementById("btn-nh-to-dimming").click();
ok(/^14\./.test(d.getElementById("dm-night").value), "dimming hours set: " + d.getElementById("dm-night").value);
ok(!d.getElementById("panel-dimming").hidden, "switched to dimming tab");
d.getElementById("tab-nighthours").click();
d.getElementById("nh-lat").value = "80";
d.getElementById("btn-nighthours").click();
ok(/between -66 and 66/.test(out()), "error shown");
d.getElementById("btn-share").click();
ok(/tab=nighthours/.test(w.location.hash), "share tab: " + w.location.hash);
process.stdout.write("ui nighthours tests: " + n + " passed\n");
