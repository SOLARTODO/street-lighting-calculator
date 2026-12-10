#!/usr/bin/env node
/* Compare calc.js against Python package outputs (tolerance 1e-6). */
"use strict";

var fs = require("fs");
var path = require("path");
var child_process = require("child_process");

var here = __dirname;
var root = path.resolve(here, "..", "..");
var slc = require(path.join(root, "docs", "calc.js"));
var expectedPath = path.join(here, "expected.json");
var gen = path.join(here, "generate_expected.py");

var py = child_process.spawnSync(process.env.PYTHON || "python3", [gen], {
  cwd: root,
  encoding: "utf8"
});
if (py.status !== 0) {
  process.stderr.write("generate_expected.py failed:\n" + (py.stdout || "") + (py.stderr || ""));
  process.exit(1);
}
process.stdout.write(py.stdout);

var cases = JSON.parse(fs.readFileSync(expectedPath, "utf8"));
var TOL = 1e-6;
var passed = 0;
var failed = 0;
var failures = [];

function almostEqual(a, b) {
  if (Object.is(a, b)) {
    return true;
  }
  if (typeof a === "number" && typeof b === "number") {
    if (!isFinite(a) || !isFinite(b)) {
      return false;
    }
    var diff = Math.abs(a - b);
    return diff <= TOL || diff <= TOL * Math.max(1, Math.abs(a), Math.abs(b));
  }
  return false;
}

function same(got, exp, trail) {
  if (exp === null || exp === undefined) {
    if (got === null || got === undefined) {
      return null;
    }
    return trail + ": expected null, got " + JSON.stringify(got);
  }
  if (typeof exp === "number") {
    if (!almostEqual(got, exp)) {
      return trail + ": expected " + exp + ", got " + got;
    }
    return null;
  }
  if (typeof exp === "boolean" || typeof exp === "string") {
    if (got !== exp) {
      return trail + ": expected " + JSON.stringify(exp) + ", got " + JSON.stringify(got);
    }
    return null;
  }
  if (Array.isArray(exp)) {
    if (!Array.isArray(got) || got.length !== exp.length) {
      return trail + ": array length " + (got && got.length) + " != " + exp.length;
    }
    var i;
    for (i = 0; i < exp.length; i += 1) {
      var errA = same(got[i], exp[i], trail + "[" + i + "]");
      if (errA) {
        return errA;
      }
    }
    return null;
  }
  if (typeof exp === "object") {
    if (typeof got !== "object" || got === null) {
      return trail + ": expected object, got " + JSON.stringify(got);
    }
    var keys = Object.keys(exp);
    var k;
    for (k = 0; k < keys.length; k += 1) {
      var key = keys[k];
      var errO = same(got[key], exp[key], trail + "." + key);
      if (errO) {
        return errO;
      }
    }
    return null;
  }
  return trail + ": unhandled type";
}

function callFn(fn, args) {
  return slc[fn].apply(null, args);
}

var c;
for (c = 0; c < cases.length; c += 1) {
  var item = cases[c];
  if (typeof slc[item.fn] !== "function") {
    failed += 1;
    failures.push(item.name + ": missing function " + item.fn);
    continue;
  }
  var got;
  try {
    got = callFn(item.fn, item.args);
  } catch (err) {
    failed += 1;
    failures.push(item.name + ": threw " + err.message);
    continue;
  }
  var mismatch = same(got, item.expected, item.fn);
  if (mismatch) {
    failed += 1;
    failures.push(item.name + " " + mismatch);
  } else {
    passed += 1;
  }
}

process.stdout.write(
  "JS vs Python: " + passed + " passed, " + failed + " failed, " + cases.length + " total (tol 1e-6)\n"
);
if (failures.length) {
  var j;
  for (j = 0; j < failures.length; j += 1) {
    process.stdout.write("  FAIL " + failures[j] + "\n");
  }
  process.exit(1);
}
