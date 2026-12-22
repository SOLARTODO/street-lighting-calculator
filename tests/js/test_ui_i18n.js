#!/usr/bin/env node
/* UI tests for the interface languages (v2.4.0) (needs jsdom; skipped when absent).
 * Run: npm i jsdom && node tests/js/test_ui_i18n.js */
"use strict";
var assert = require("assert");
var fs = require("fs");
var path = require("path");
var JSDOM;
try { JSDOM = require("jsdom").JSDOM; } catch (e) {
  process.stdout.write("ui i18n: skipped (jsdom not installed)\n");
  process.exit(0);
}
var docs = path.join(__dirname, "..", "..", "docs");
var html = fs.readFileSync(path.join(docs, "index.html"), "utf8");
var LANGS = ["es", "fr", "ar", "pt", "ru", "ko", "ja"];
var n = 0;
function ok(cond, msg) { assert.ok(cond, msg); n += 1; }
function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

function open(query) {
  var dom = new JSDOM(html, { runScripts: "outside-only", url: "https://example.test/" + (query || "") });
  var w = dom.window;
  w.eval(fs.readFileSync(path.join(docs, "calc.js"), "utf8"));
  w.eval(fs.readFileSync(path.join(docs, "i18n.js"), "utf8"));
  html.split("<script>").slice(1).map(function (s) { return s.split("</script>")[0]; }).forEach(function (s) { w.eval(s); });
  return w;
}
function text(d, sel) { return d.querySelector(sel).textContent.replace(/\s+/g, " ").trim(); }
function choose(w, lang) {
  var sel = w.document.getElementById("ui-lang");
  sel.value = lang;
  sel.dispatchEvent(new w.Event("change"));
}

(async function () {
  var w = open();
  var d = w.document;
  await wait(200);
  ok(d.getElementById("ui-lang"), "language selector added");
  var opts = Array.prototype.map.call(d.querySelectorAll("#ui-lang option"), function (o) { return o.value; });
  assert.deepStrictEqual(opts, ["en"].concat(LANGS)); n += 1;
  ok(w.SLC_I18N.getLanguage() === "en", "default English");
  ok(text(d, "#tab-class") === "Lighting class", "English tab");
  var englishIntro = text(d, ".intro p");
  var englishFooterLinks = Array.prototype.map.call(d.querySelectorAll("footer a"), function (a) { return a.getAttribute("href"); }).join(" ");
  d.getElementById("btn-class").click();
  await wait(100);
  var englishResult = text(d, "#out-class");
  ok(/Preliminary selection reference only; construction must follow project-issued construction drawings\./.test(englishResult), "English disclaimer");

  for (var i = 0; i < LANGS.length; i += 1) {
    var lang = LANGS[i];
    choose(w, lang);
    await wait(150);
    ok(w.SLC_I18N.getLanguage() === lang, "language " + lang);
    ok(d.documentElement.getAttribute("lang") === lang, "html lang " + lang);
    ok(d.documentElement.getAttribute("dir") === (lang === "ar" ? "rtl" : "ltr"), "direction " + lang);
    ok(text(d, "#tab-class") !== "Lighting class" && text(d, "#tab-class").length > 0, "tab translated " + lang);
    ok(text(d, ".intro p") !== englishIntro, "intro translated " + lang);
    ok(/SOLARTODO LIMITED/.test(text(d, ".intro p")), "brand kept " + lang);
    var res = text(d, "#out-class");
    ok(res !== englishResult, "existing result translated " + lang);
    var dict = w.SLC_I18N.dictionaries[lang];
    ok(res.indexOf(dict["Preliminary selection reference only; construction must follow project-issued construction drawings."]) !== -1, "disclaimer translated " + lang);
    ok(/M3/.test(res) && /14\.29 lx/.test(res), "numbers and class id unchanged " + lang);
    var links = Array.prototype.map.call(d.querySelectorAll("footer a"), function (a) { return a.getAttribute("href"); }).join(" ");
    ok(links === englishFooterLinks, "footer links kept " + lang);
    ok(d.getElementById("app-version") && /^v\d+\.\d+\.\d+$/.test(d.getElementById("app-version").textContent), "version span kept " + lang);
    /* a new calculation is rendered in the chosen language */
    d.getElementById("tab-nighthours").click();
    d.getElementById("btn-nighthours").click();
    await wait(150);
    var nh = text(d, "#out-nighthours");
    ok(nh.indexOf(dict["Annual mean per night"]) !== -1, "new result translated " + lang + ": " + nh.slice(0, 80));
    ok(nh.indexOf("Annual mean per night") === -1, "no English label left " + lang);
    d.getElementById("tab-class").click();
  }

  choose(w, "en");
  await wait(150);
  ok(text(d, "#tab-class") === "Lighting class", "back to English tabs");
  ok(text(d, ".intro p") === englishIntro, "back to English intro");
  ok(d.documentElement.getAttribute("dir") === "ltr", "back to ltr");
  d.getElementById("btn-class").click();
  await wait(100);
  ok(text(d, "#out-class") === englishResult, "back to English result");

  /* ?lang= selects the language on load */
  var w2 = open("?lang=ja");
  await wait(200);
  ok(w2.SLC_I18N.getLanguage() === "ja", "query lang");
  ok(text(w2.document, "#tab-class") !== "Lighting class", "query lang translated");
  var w3 = open("?lang=xx");
  await wait(200);
  ok(w3.SLC_I18N.getLanguage() === "en", "unknown lang falls back to English");

  /* dictionaries: same keys, brand and SOLARTODO links untouched, no prices */
  var dicts = w.SLC_I18N.dictionaries;
  LANGS.forEach(function (lang) {
    var vals = Object.keys(dicts[lang]).map(function (k) { return dicts[lang][k]; }).join("\n");
    ok(!/\$\s*\d|\d\s*(USD|EUR)\b/.test(vals), "no prices " + lang);
    ok(!/12\.0 m|62 m\/s/.test(vals), "no forbidden SKYHUB figures " + lang);
  });
  process.stdout.write("ui i18n tests: " + n + " passed\n");
  process.exit(0);
})().catch(function (e) { console.error(e); process.exit(1); });
