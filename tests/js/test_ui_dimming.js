/* UI test for the Dimming energy tab (v2.1.0), needs jsdom. */
"use strict";
var assert = require("assert"), fs = require("fs"), path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) { process.stdout.write("ui dimming: skipped (jsdom not installed)\n"); process.exit(0); }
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
function out() { return d.getElementById("out-dimming").textContent; }

var VER = fs.readFileSync(path.join(root, "VERSION"), "utf8").trim();
ok(d.getElementById("app-version").textContent.indexOf("v" + VER) >= 0, "header version = VERSION");
ok(d.querySelector("footer").textContent.indexOf("Version " + VER) >= 0, "footer version = VERSION");
ok(w.SLC.VERSION === VER, "calc.js version = VERSION");
ok(html.indexOf('"softwareVersion": "' + VER + '"') >= 0, "JSON-LD version = VERSION");
ok(d.getElementById("tab-dimming"), "dimming tab exists");
d.getElementById("tab-dimming").click();
ok(!d.getElementById("panel-dimming").hidden, "panel visible");
// default: 60 W x 50 poles, midnight 50 %, 12 h
d.getElementById("btn-dimming").click();
ok(/Annual luminaire energy without dimming13140 kWh/.test(out()), "baseline kWh: " + out());
ok(/Annual luminaire energy with dimming9855 kWh/.test(out()), "dimmed kWh");
ok(/3285 kWh\s+\(25\.0 %\)/.test(out()), "saving 25 %");
ok(!/CO2e/.test(out()), "no emission figure without a user factor");
var hrefs = Array.prototype.map.call(d.querySelectorAll("#out-dimming a"), function (a) { return a.getAttribute("href"); });
ok(hrefs.indexOf("https://solartodo.com/products/smart-streetlight") >= 0, "solartodo lighting page link");
ok(hrefs.indexOf("https://mall.solartodo.com/c/led-street-light-head") >= 0, "mall engineering lighting category link");
ok(hrefs.every(function (u) { return /^https:\/\/(mall\.)?solartodo\.com\//.test(u); }), "solartodo links only");
ok(/Preliminary selection reference only; construction must follow project-issued construction drawings\./.test(out()), "disclaimer");
ok(!/price|\$|€|USD/i.test(out().replace(/no prices/gi, "")), "no prices or currency");
// custom blocks with motion sensing and a user emission factor
set("dm-preset", "custom");
set("dm-b1h", "5"); set("dm-b1p", "100"); set("dm-b2h", "7"); set("dm-b2p", "30");
set("dm-b3h", ""); set("dm-b4h", "");
set("dm-boost", "100"); set("dm-occ", "10"); set("dm-ef", "0.5");
d.getElementById("btn-dimming").click();
ok(/effective 37\.0 % with motion boost/.test(out()), "motion effective level");
ok(/Custom blocks/.test(out()), "custom schedule label");
ok(/your factor 0\.500 kg CO2e\/kWh/.test(out()), "emission only with the user factor");
// error path
set("dm-b2p", "150");
d.getElementById("btn-dimming").click();
ok(/between 0 and 100/.test(out()), "level validation message");
set("dm-b2p", "30");
// share link
d.getElementById("btn-share").click();
ok(/tab=dimming/.test(w.location.hash) && /dm-preset=custom/.test(w.location.hash), "share link stores dimming tab: " + w.location.hash);
process.stdout.write("ui dimming tests: " + n + " passed\n");
