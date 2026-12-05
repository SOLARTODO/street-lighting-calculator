/* SOLARTODO street lighting calculator — calculation engine.
 * Port of the Python package street_lighting_calculator. No external deps.
 * Works in Node (module.exports) and in the browser (global SLC).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.SLC = factory();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  var DEFAULT_Q0 = 0.07;
  var STANDARD_NOTE = (
    "Indicative values commonly associated with EN 13201-2 and CIE 115, " +
    "for preliminary and educational use only. Confirm against the current " +
    "official standard before project use."
  );
  var CAVEATS = (
    "This suggestion is a simplified, opinionated helper in the style of " +
    "EN 13201-1 / CIE 115 class families. It is not the official decision " +
    "table (which also considers traffic composition, navigational task, " +
    "parked vehicles, ambient luminosity, facial recognition and other " +
    "parameters). Verify the class, and every photometric figure, against " +
    "the current standards and the project brief."
  );

  var AREA_TYPES = ["traffic_route", "conflict_area", "pedestrian_or_residential"];
  var VOLUME_LEVELS = ["low", "medium", "high"];
  var COMPLEXITY_LEVELS = ["low", "medium", "high"];
  var PEDESTRIAN_LEVELS = ["low", "medium", "high"];
  var ARRANGEMENTS = ["single_sided", "staggered", "opposite"];
  var HEIGHT_ARRANGEMENTS = ["single_sided", "staggered", "opposite", "high_mast"];

  var DEFAULT_REVIEW_S_OVER_H = 4.0;
  var DEFAULT_POOR_S_OVER_H = 5.0;
  var SINGLE_SIDED_REVIEW_W_OVER_H = 1.2;
  var STAGGERED_REVIEW_W_OVER_H = 1.6;
  var OPPOSITE_REVIEW_W_OVER_H = 2.2;
  var LUMINAIRES_PER_SPAN = { single_sided: 1, staggered: 2, opposite: 2 };

  function pyRound(value, ndigits) {
    if (ndigits === undefined || ndigits === null) {
      ndigits = 0;
    }
    var factor = Math.pow(10, ndigits);
    var scaled = value * factor;
    var sign = scaled < 0 ? -1 : 1;
    var abs = Math.abs(scaled);
    var floor = Math.floor(abs);
    var frac = abs - floor;
    var eps = Number.EPSILON * (Math.abs(abs) + 1) * 4;
    var intPart;
    if (frac > 0.5 + eps) {
      intPart = floor + 1;
    } else if (frac < 0.5 - eps) {
      intPart = floor;
    } else if (floor % 2 === 0) {
      intPart = floor;
    } else {
      intPart = floor + 1;
    }
    return sign * intPart / factor;
  }

  function formatG(value) {
    if (!isFinite(value)) {
      return String(value);
    }
    if (Object.is(value, -0)) {
      return "-0";
    }
    if (value === 0) {
      return "0";
    }
    var sign = value < 0 ? "-" : "";
    var abs = Math.abs(value);
    var exp = Math.floor(Math.log(abs) / Math.LN10);
    if (!isFinite(exp)) {
      return String(value);
    }
    var precision = 6;
    if (exp < -4 || exp >= precision) {
      var mant = abs / Math.pow(10, exp);
      var roundedMant = pyRound(mant, precision - 1);
      if (roundedMant >= 10) {
        roundedMant /= 10;
        exp += 1;
      }
      var mantStr = stripTrailingZeros(toFixedExact(roundedMant, precision - 1));
      return sign + mantStr + "e" + (exp >= 0 ? "+" : "") + String(exp);
    }
    var rounded = pyRound(abs, precision - 1 - exp);
    return sign + stripTrailingZeros(toFixedExact(rounded, Math.max(0, precision - 1 - exp)));
  }

  function toFixedExact(value, digits) {
    if (digits <= 0) {
      return String(Math.abs(pyRound(value, 0)));
    }
    var factor = Math.pow(10, digits);
    var n = Math.abs(pyRound(value, digits));
    var intPart = Math.floor(n + 1e-12);
    var frac = Math.round((n - intPart) * factor);
    if (frac >= factor) {
      intPart += 1;
      frac = 0;
    }
    var fracStr = String(frac);
    while (fracStr.length < digits) {
      fracStr = "0" + fracStr;
    }
    return String(intPart) + "." + fracStr;
  }

  function stripTrailingZeros(s) {
    if (s.indexOf(".") === -1) {
      return s;
    }
    var i = s.length - 1;
    while (i > 0 && s.charAt(i) === "0") {
      i -= 1;
    }
    if (s.charAt(i) === ".") {
      i -= 1;
    }
    return s.slice(0, i + 1);
  }

  function formatFixed(value, digits) {
    var sign = value < 0 ? "-" : "";
    return sign + toFixedExact(Math.abs(pyRound(value, digits)), digits);
  }

  function pyRepr(value) {
    if (value === null || value === undefined) {
      return "None";
    }
    if (typeof value === "string") {
      return "'" + value.replace(/\\/g, "\\\\").replace(/'/g, "\\'") + "'";
    }
    if (typeof value === "boolean") {
      return value ? "True" : "False";
    }
    if (typeof value === "number") {
      if (!isFinite(value)) {
        return String(value);
      }
      if (Number.isInteger(value)) {
        return String(value);
      }
      return String(value);
    }
    return String(value);
  }

  function requirePositive(name, value) {
    if (value === null || value === undefined || !isFinite(Number(value)) || value <= 0) {
      throw new Error(name + " must be a positive number, got " + pyRepr(value) + ".");
    }
    return Number(value);
  }

  function requireUnitInterval(name, value, allowOne) {
    if (allowOne === undefined) {
      allowOne = true;
    }
    value = Number(value);
    var upperOk = allowOne ? value <= 1.0 : value < 1.0;
    if (value <= 0 || !upperOk) {
      var bound = allowOne ? "1" : "less than 1";
      throw new Error(
        name + " must be greater than 0 and at most " + bound + ", got " + pyRepr(value) + "."
      );
    }
    return value;
  }

  function requireOneOf(name, value, allowed) {
    var key = String(value).trim().toLowerCase().replace(/ /g, "_").replace(/-/g, "_");
    if (allowed.indexOf(key) === -1) {
      throw new Error(
        name + " must be one of: " + allowed.join(", ") + ". Got " + pyRepr(value) + "."
      );
    }
    return key;
  }

  function mClass(classId, description, lav, uo, ul, q0) {
    if (q0 === undefined) {
      q0 = DEFAULT_Q0;
    }
    return {
      class_id: classId,
      family: "M",
      description: description,
      quantity: "luminance",
      average_luminance_cd_m2: lav,
      average_illuminance_lx: null,
      overall_uniformity_uo: uo,
      longitudinal_uniformity_ul: ul,
      minimum_illuminance_lx: null,
      approximate_illuminance_lx: pyRound(lav / q0, 2),
      source_note: STANDARD_NOTE
    };
  }

  function cClass(classId, description, eAvg, uo) {
    return {
      class_id: classId,
      family: "C",
      description: description,
      quantity: "illuminance",
      average_luminance_cd_m2: null,
      average_illuminance_lx: eAvg,
      overall_uniformity_uo: uo,
      longitudinal_uniformity_ul: null,
      minimum_illuminance_lx: pyRound(eAvg * uo, 2),
      approximate_illuminance_lx: eAvg,
      source_note: STANDARD_NOTE
    };
  }

  function pClass(classId, description, eAvg, eMin) {
    return {
      class_id: classId,
      family: "P",
      description: description,
      quantity: "illuminance",
      average_luminance_cd_m2: null,
      average_illuminance_lx: eAvg,
      overall_uniformity_uo: eAvg ? pyRound(eMin / eAvg, 3) : null,
      longitudinal_uniformity_ul: null,
      minimum_illuminance_lx: eMin,
      approximate_illuminance_lx: eAvg,
      source_note: STANDARD_NOTE
    };
  }

  var LIGHTING_CLASSES = {
    M1: mClass("M1", "Highest motor-traffic class; high-speed, high-volume or complex routes", 2.00, 0.40, 0.70),
    M2: mClass("M2", "Major highways and dual carriageways with high traffic importance", 1.50, 0.40, 0.70),
    M3: mClass("M3", "Urban arterials and important collectors", 1.00, 0.40, 0.60),
    M4: mClass("M4", "Typical urban roads of moderate importance", 0.75, 0.40, 0.60),
    M5: mClass("M5", "Local roads with modest traffic", 0.50, 0.35, 0.40),
    M6: mClass("M6", "Low-speed, low-volume access roads", 0.30, 0.35, 0.40),
    C0: cClass("C0", "Highest conflict-area class (complex, high-speed junctions)", 50.0, 0.40),
    C1: cClass("C1", "Major conflict areas and busy junctions", 30.0, 0.40),
    C2: cClass("C2", "Urban conflict areas, typical junctions and crossings", 20.0, 0.40),
    C3: cClass("C3", "Moderate conflict areas", 15.0, 0.40),
    C4: cClass("C4", "Minor conflict areas", 10.0, 0.40),
    C5: cClass("C5", "Low-importance conflict areas", 7.5, 0.40),
    P1: pClass("P1", "High pedestrian / cycle activity, commercial or busy public areas", 15.0, 3.0),
    P2: pClass("P2", "Busy pedestrian or mixed-use public areas", 10.0, 2.0),
    P3: pClass("P3", "Typical residential streets and well-used footways", 7.5, 1.5),
    P4: pClass("P4", "Ordinary residential streets and footways", 5.0, 1.0),
    P5: pClass("P5", "Low-use residential access and footways", 3.0, 0.6),
    P6: pClass("P6", "Very low-use pedestrian areas", 2.0, 0.4)
  };

  var CLASS_ORDER = ["M1", "M2", "M3", "M4", "M5", "M6", "C0", "C1", "C2", "C3", "C4", "C5", "P1", "P2", "P3", "P4", "P5", "P6"];

  function cloneClass(c) {
    return {
      class_id: c.class_id,
      family: c.family,
      description: c.description,
      quantity: c.quantity,
      average_luminance_cd_m2: c.average_luminance_cd_m2,
      average_illuminance_lx: c.average_illuminance_lx,
      overall_uniformity_uo: c.overall_uniformity_uo,
      longitudinal_uniformity_ul: c.longitudinal_uniformity_ul,
      minimum_illuminance_lx: c.minimum_illuminance_lx,
      approximate_illuminance_lx: c.approximate_illuminance_lx,
      source_note: c.source_note
    };
  }

  function listClasses(family) {
    if (family === undefined || family === null || family === "") {
      return CLASS_ORDER.map(function (k) { return cloneClass(LIGHTING_CLASSES[k]); });
    }
    var key = String(family).trim().toUpperCase();
    if (key !== "M" && key !== "C" && key !== "P") {
      throw new Error("family must be 'M', 'C', 'P', or None.");
    }
    return CLASS_ORDER.filter(function (k) {
      return LIGHTING_CLASSES[k].family === key;
    }).map(function (k) { return cloneClass(LIGHTING_CLASSES[k]); });
  }

  function getLightingClass(classId, q0) {
    if (q0 === undefined || q0 === null) {
      q0 = DEFAULT_Q0;
    }
    var key = String(classId).trim().toUpperCase();
    if (!Object.prototype.hasOwnProperty.call(LIGHTING_CLASSES, key)) {
      throw new Error(
        "Unknown lighting class " + pyRepr(classId) + ". Known classes: " + CLASS_ORDER.join(", ") + "."
      );
    }
    var criteria = LIGHTING_CLASSES[key];
    if (criteria.family === "M" && q0 !== DEFAULT_Q0) {
      requirePositive("q0", q0);
      var out = cloneClass(criteria);
      out.approximate_illuminance_lx = pyRound((criteria.average_luminance_cd_m2 || 0) / q0, 2);
      out.source_note = criteria.source_note + " Approximate illuminance uses the supplied q0 = " + String(q0) + " cd/(m2.lx).";
      return out;
    }
    return cloneClass(criteria);
  }

  function luminanceToApproxIlluminance(luminanceCdM2, q0) {
    if (q0 === undefined || q0 === null) {
      q0 = DEFAULT_Q0;
    }
    requirePositive("luminance_cd_m2", luminanceCdM2);
    requirePositive("q0", q0);
    return luminanceCdM2 / q0;
  }

  function neighbours(classId) {
    var family = classId.charAt(0);
    var idx = parseInt(classId.slice(1), 10);
    var lo = family === "C" ? 0 : 1;
    var hi = family === "C" ? 5 : 6;
    var out = [];
    if (idx - 1 >= lo) {
      out.push(family + String(idx - 1));
    }
    if (idx + 1 <= hi) {
      out.push(family + String(idx + 1));
    }
    return out;
  }

  function clampIndex(value, lo, hi) {
    return Math.max(lo, Math.min(hi, value));
  }

  function suggestM(speed, volume, complexity) {
    var base;
    var speedBit;
    if (speed === null || speed === undefined) {
      base = 4;
      speedBit = "No design speed was given, so the helper starts from a typical urban M4.";
    } else if (speed >= 100) {
      base = 2;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as high-speed (starting from M2).";
    } else if (speed >= 80) {
      base = 3;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as a major inter-urban route (starting from M3).";
    } else if (speed >= 60) {
      base = 3;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as a higher-speed urban / inter-urban road (starting from M3).";
    } else if (speed >= 50) {
      base = 4;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as a typical urban road (starting from M4).";
    } else if (speed >= 30) {
      base = 5;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as a local road (starting from M5).";
    } else {
      base = 6;
      speedBit = "Design speed " + formatG(speed) + " km/h is treated as a low-speed access road (starting from M6).";
    }
    var shift = 0;
    var parts = [speedBit];
    if (volume === "high") {
      shift -= 1;
      parts.push("High traffic volume tightens the class by one step.");
    } else if (volume === "low") {
      shift += 1;
      parts.push("Low traffic volume relaxes the class by one step.");
    }
    if (complexity === "high") {
      shift -= 1;
      parts.push("High layout complexity (junctions, conflict, navigational demand) tightens the class by one step.");
    }
    var idx = clampIndex(base + shift, 1, 6);
    return ["M" + String(idx), parts.join(" ")];
  }

  function suggestC(speed, volume, complexity) {
    var score = 3;
    var bits = ["Conflict-area helper starts from a moderate C3."];
    if (speed !== null && speed !== undefined) {
      if (speed >= 90) {
        score -= 2;
        bits.push("Design speed " + formatG(speed) + " km/h is high, so the class is tightened by two steps.");
      } else if (speed >= 60) {
        score -= 1;
        bits.push("Design speed " + formatG(speed) + " km/h tightens the class by one step.");
      } else if (speed < 30) {
        score += 1;
        bits.push("Design speed " + formatG(speed) + " km/h relaxes the class by one step.");
      } else {
        bits.push("Design speed " + formatG(speed) + " km/h is in a typical urban band.");
      }
    }
    if (volume === "high") {
      score -= 1;
      bits.push("High traffic volume tightens the class by one step.");
    } else if (volume === "low") {
      score += 1;
      bits.push("Low traffic volume relaxes the class by one step.");
    }
    if (complexity === "high") {
      score -= 1;
      bits.push("High junction complexity tightens the class by one step.");
    } else if (complexity === "low") {
      score += 1;
      bits.push("Low junction complexity relaxes the class by one step.");
    }
    var idx = clampIndex(score, 0, 5);
    return ["C" + String(idx), bits.join(" ")];
  }

  function suggestP(pedestrians, volume, complexity) {
    var base;
    var bits;
    if (pedestrians === "high") {
      base = 2;
      bits = ["High pedestrian activity starts from P2."];
    } else if (pedestrians === "medium") {
      base = 4;
      bits = ["Medium pedestrian activity starts from P4."];
    } else {
      base = 5;
      bits = ["Low pedestrian activity starts from P5."];
    }
    var shift = 0;
    if (volume === "high" || complexity === "high") {
      shift -= 1;
      bits.push("High adjacent traffic or complexity tightens the class by one step.");
    }
    if (volume === "low" && complexity === "low" && pedestrians !== "high") {
      shift += 1;
      bits.push("Low traffic and low complexity relax the class by one step.");
    }
    var idx = clampIndex(base + shift, 1, 6);
    return ["P" + String(idx), bits.join(" ")];
  }

  function suggestLightingClass(areaType, designSpeedKmh, trafficVolume, complexity, pedestrianActivity, q0) {
    if (trafficVolume === undefined || trafficVolume === null || trafficVolume === "") {
      trafficVolume = "medium";
    }
    if (complexity === undefined || complexity === null || complexity === "") {
      complexity = "medium";
    }
    if (pedestrianActivity === undefined || pedestrianActivity === null || pedestrianActivity === "") {
      pedestrianActivity = "medium";
    }
    if (q0 === undefined || q0 === null) {
      q0 = DEFAULT_Q0;
    }
    var area = requireOneOf("area_type", areaType, AREA_TYPES);
    var volume = requireOneOf("traffic_volume", trafficVolume, VOLUME_LEVELS);
    var complex_ = requireOneOf("complexity", complexity, COMPLEXITY_LEVELS);
    var pedestrians = requireOneOf("pedestrian_activity", pedestrianActivity, PEDESTRIAN_LEVELS);
    var speed = designSpeedKmh;
    if (speed !== null && speed !== undefined) {
      requirePositive("design_speed_kmh", speed);
    }
    var pair;
    if (area === "traffic_route") {
      pair = suggestM(speed, volume, complex_);
    } else if (area === "conflict_area") {
      pair = suggestC(speed, volume, complex_);
    } else {
      pair = suggestP(pedestrians, volume, complex_);
    }
    var classId = pair[0];
    var rationale = pair[1];
    var criteria = getLightingClass(classId, q0);
    return {
      suggested_class: classId,
      family: criteria.family,
      rationale: rationale,
      criteria: criteria,
      alternatives: neighbours(classId),
      caveats: CAVEATS
    };
  }

  function usefulFlux(phi, n, uf, mf) {
    return phi * n * uf * mf;
  }

  function averageIlluminance(luminousFluxLm, utilizationFactor, maintenanceFactor, spacingM, widthM, luminairesPerSpan) {
    if (luminairesPerSpan === undefined || luminairesPerSpan === null) {
      luminairesPerSpan = 1;
    }
    var phi = requirePositive("luminous_flux_lm", luminousFluxLm);
    var uf = requireUnitInterval("utilization_factor", utilizationFactor);
    var mf = requireUnitInterval("maintenance_factor", maintenanceFactor);
    var spacing = requirePositive("spacing_m", spacingM);
    var width = requirePositive("width_m", widthM);
    if (luminairesPerSpan < 1) {
      throw new Error("luminaires_per_span must be an integer >= 1.");
    }
    var n = Math.trunc(luminairesPerSpan);
    var useful = usefulFlux(phi, n, uf, mf);
    var area = spacing * width;
    return {
      average_illuminance_lx: useful / area,
      luminous_flux_lm: phi,
      luminaires_per_span: n,
      utilization_factor: uf,
      maintenance_factor: mf,
      spacing_m: spacing,
      width_m: width,
      area_m2: area,
      useful_flux_lm: useful,
      formula: "E_avg = (Phi * n * UF * MF) / (S * W)"
    };
  }

  function maxPoleSpacing(luminousFluxLm, utilizationFactor, maintenanceFactor, targetEAvgLx, widthM, luminairesPerSpan) {
    if (luminairesPerSpan === undefined || luminairesPerSpan === null) {
      luminairesPerSpan = 1;
    }
    var phi = requirePositive("luminous_flux_lm", luminousFluxLm);
    var uf = requireUnitInterval("utilization_factor", utilizationFactor);
    var mf = requireUnitInterval("maintenance_factor", maintenanceFactor);
    var target = requirePositive("target_e_avg_lx", targetEAvgLx);
    var width = requirePositive("width_m", widthM);
    if (luminairesPerSpan < 1) {
      throw new Error("luminaires_per_span must be an integer >= 1.");
    }
    var n = Math.trunc(luminairesPerSpan);
    var useful = usefulFlux(phi, n, uf, mf);
    return {
      max_spacing_m: useful / (target * width),
      target_illuminance_lx: target,
      luminous_flux_lm: phi,
      luminaires_per_span: n,
      utilization_factor: uf,
      maintenance_factor: mf,
      width_m: width,
      useful_flux_lm: useful,
      formula: "S_max = (Phi * n * UF * MF) / (E_target * W)",
      note: (
        "This spacing meets the target *average* illuminance only. " +
        "Uniformity often requires a tighter spacing-to-mounting-height " +
        "ratio (typically around 3 to 4 for street lighting). Check the " +
        "layout helper and a point-by-point photometric calculation."
      )
    };
  }

  function requiredLuminousFlux(targetEAvgLx, utilizationFactor, maintenanceFactor, spacingM, widthM, luminairesPerSpan) {
    if (luminairesPerSpan === undefined || luminairesPerSpan === null) {
      luminairesPerSpan = 1;
    }
    var target = requirePositive("target_e_avg_lx", targetEAvgLx);
    var uf = requireUnitInterval("utilization_factor", utilizationFactor);
    var mf = requireUnitInterval("maintenance_factor", maintenanceFactor);
    var spacing = requirePositive("spacing_m", spacingM);
    var width = requirePositive("width_m", widthM);
    if (luminairesPerSpan < 1) {
      throw new Error("luminaires_per_span must be an integer >= 1.");
    }
    var n = Math.trunc(luminairesPerSpan);
    return (target * spacing * width) / (n * uf * mf);
  }

  function luminairesPerSpanFor(arrangement) {
    var key = requireOneOf("arrangement", arrangement, ARRANGEMENTS);
    return LUMINAIRES_PER_SPAN[key];
  }

  function checkLayout(spacingM, mountingHeightM, roadWidthM, arrangement, reviewSOverH, poorSOverH) {
    if (arrangement === undefined || arrangement === null || arrangement === "") {
      arrangement = "single_sided";
    }
    if (reviewSOverH === undefined || reviewSOverH === null) {
      reviewSOverH = DEFAULT_REVIEW_S_OVER_H;
    }
    if (poorSOverH === undefined || poorSOverH === null) {
      poorSOverH = DEFAULT_POOR_S_OVER_H;
    }
    var spacing = requirePositive("spacing_m", spacingM);
    var height = requirePositive("mounting_height_m", mountingHeightM);
    var width = requirePositive("road_width_m", roadWidthM);
    var arr = requireOneOf("arrangement", arrangement, ARRANGEMENTS);
    requirePositive("review_s_over_h", reviewSOverH);
    requirePositive("poor_s_over_h", poorSOverH);
    if (poorSOverH < reviewSOverH) {
      throw new Error("poor_s_over_h must be >= review_s_over_h.");
    }
    var sH = spacing / height;
    var wH = width / height;
    var flags = [];
    var notes = [
      "Thresholds are indicative design practice, not EN 13201 or CIE 115 limits.",
      "Confirm uniformity, glare and edge criteria with a point-by-point calculation."
    ];
    if (sH > poorSOverH) {
      flags.push(
        "S/H = " + formatFixed(sH, 2) + " is above " + formatG(poorSOverH) +
        " and is likely to give poor uniformity."
      );
    } else if (sH > reviewSOverH) {
      flags.push(
        "S/H = " + formatFixed(sH, 2) + " is above the usual planning ratio of " +
        formatG(reviewSOverH) + "; review uniformity."
      );
    }
    if (arr === "single_sided" && wH > SINGLE_SIDED_REVIEW_W_OVER_H) {
      flags.push(
        "W/H = " + formatFixed(wH, 2) + " is wide for a single-sided layout; the far side may be under-lit. " +
        "Consider staggered or opposite poles, or a taller mounting height."
      );
    } else if (arr === "staggered" && wH > STAGGERED_REVIEW_W_OVER_H) {
      flags.push(
        "W/H = " + formatFixed(wH, 2) + " is wide even for a staggered layout; consider opposite poles or a taller height."
      );
    } else if (arr === "opposite" && wH > OPPOSITE_REVIEW_W_OVER_H) {
      flags.push(
        "W/H = " + formatFixed(wH, 2) + " is very wide; check far-lane illuminance and consider a taller height or a mid-reservation row."
      );
    }
    if (arr === "single_sided") {
      notes.push("Single-sided: n = 1 luminaire per span S in the lumen method.");
    } else if (arr === "staggered") {
      notes.push(
        "Staggered: n = 2 luminaires per span S (one each side, offset by about S/2) " +
        "when S is the spacing along one row."
      );
    } else {
      notes.push(
        "Opposite: n = 2 luminaires per span S (paired, same stations) " +
        "when S is the spacing along one row."
      );
    }
    var okFlags = true;
    var i;
    for (i = 0; i < flags.length; i += 1) {
      var f = flags[i];
      if (f.indexOf("likely to give poor") !== -1 || f.indexOf("may be under-lit") !== -1 || f.indexOf("very wide") !== -1) {
        okFlags = false;
      }
    }
    return {
      arrangement: arr,
      spacing_m: spacing,
      mounting_height_m: height,
      road_width_m: width,
      spacing_to_height: sH,
      width_to_height: wH,
      luminaires_per_span: LUMINAIRES_PER_SPAN[arr],
      flags: flags,
      ok_for_preliminary_use: okFlags && sH <= reviewSOverH,
      notes: notes
    };
  }

  function recommendedSpacing(mountingHeightM, targetSOverH) {
    if (targetSOverH === undefined || targetSOverH === null) {
      targetSOverH = 3.5;
    }
    var height = requirePositive("mounting_height_m", mountingHeightM);
    var ratio = requirePositive("target_s_over_h", targetSOverH);
    return height * ratio;
  }

  function spacingCappedByRatio(
    luminousFluxLm,
    utilizationFactor,
    maintenanceFactor,
    targetEAvgLx,
    widthM,
    mountingHeightM,
    arrangement,
    maxSOverH
  ) {
    if (arrangement === undefined || arrangement === null || arrangement === "") {
      arrangement = "single_sided";
    }
    if (maxSOverH === undefined || maxSOverH === null) {
      maxSOverH = DEFAULT_REVIEW_S_OVER_H;
    }
    var arr = requireOneOf("arrangement", arrangement, ARRANGEMENTS);
    var height = requirePositive("mounting_height_m", mountingHeightM);
    var maxRatio = requirePositive("max_s_over_h", maxSOverH);
    var uf = requireUnitInterval("utilization_factor", utilizationFactor);
    var mf = requireUnitInterval("maintenance_factor", maintenanceFactor);
    var n = LUMINAIRES_PER_SPAN[arr];
    var photo = maxPoleSpacing(luminousFluxLm, uf, mf, targetEAvgLx, widthM, n);
    var cap = height * maxRatio;
    var chosen;
    var binding;
    if (photo.max_spacing_m <= cap) {
      chosen = photo.max_spacing_m;
      binding = "average_illuminance";
    } else {
      chosen = cap;
      binding = "spacing_to_height";
    }
    var layout = checkLayout(chosen, height, widthM, arr);
    var achieved = averageIlluminance(luminousFluxLm, uf, mf, chosen, widthM, n);
    return {
      arrangement: arr,
      luminaires_per_span: n,
      photometric_max_spacing_m: photo.max_spacing_m,
      uniformity_cap_spacing_m: cap,
      recommended_spacing_m: chosen,
      binding_constraint: binding,
      achieved_average_illuminance_lx: achieved.average_illuminance_lx,
      layout: layout,
      note: (
        "Recommended spacing is the lesser of lumen-method S_max and " +
        "H * max_S/H (max_S/H = " + formatG(maxRatio) + "). " +
        "This is still a preliminary figure."
      )
    };
  }

  function luminairesForArea(
    targetEAvgLx,
    areaM2,
    luminousFluxLm,
    utilizationFactor,
    maintenanceFactor,
    luminairesPerMast
  ) {
    if (luminairesPerMast === undefined || luminairesPerMast === null) {
      luminairesPerMast = 1;
    }
    var target = requirePositive("target_e_avg_lx", targetEAvgLx);
    var area = requirePositive("area_m2", areaM2);
    var phi = requirePositive("luminous_flux_lm", luminousFluxLm);
    var uf = requireUnitInterval("utilization_factor", utilizationFactor);
    var mf = requireUnitInterval("maintenance_factor", maintenanceFactor);
    if (luminairesPerMast < 1) {
      throw new Error("luminaires_per_mast must be an integer >= 1.");
    }
    var perMast = Math.trunc(luminairesPerMast);
    var exact = (target * area) / (phi * uf * mf);
    var nLuminaires = Math.max(1, Math.ceil(exact - 1e-12));
    var nMasts = Math.max(1, Math.ceil(nLuminaires / perMast));
    var installed = nMasts * perMast;
    return {
      target_illuminance_lx: target,
      area_m2: area,
      luminous_flux_lm: phi,
      utilization_factor: uf,
      maintenance_factor: mf,
      exact_luminaire_count: exact,
      luminaires_required: nLuminaires,
      luminaires_per_mast: perMast,
      masts_required: nMasts,
      installed_luminaires: installed,
      achieved_illuminance_lx: (installed * phi * uf * mf) / area,
      formula: "N = (E_target * A) / (Phi * UF * MF)"
    };
  }

  function suggestMastGrid(lengthM, widthM, mountingHeightM, spacingToHeight) {
    if (spacingToHeight === undefined || spacingToHeight === null) {
      spacingToHeight = 3.0;
    }
    var length = requirePositive("length_m", lengthM);
    var width = requirePositive("width_m", widthM);
    var height = requirePositive("mounting_height_m", mountingHeightM);
    var ratio = requirePositive("spacing_to_height", spacingToHeight);
    var target = ratio * height;
    var nx = Math.max(1, Math.ceil(length / target - 1e-12));
    var ny = Math.max(1, Math.ceil(width / target - 1e-12));
    return {
      length_m: length,
      width_m: width,
      mounting_height_m: height,
      spacing_to_height: ratio,
      target_spacing_m: target,
      masts_along_length: nx,
      masts_along_width: ny,
      total_masts: nx * ny,
      actual_spacing_length_m: length / nx,
      actual_spacing_width_m: width / ny,
      note: (
        "Geometric planning grid only. Compare this mast count with the " +
        "lumen-method count and use the more conservative figure, then " +
        "verify with a point-by-point photometric calculation. " +
        "Typical planning S/H for high-mast area lighting is about 2.5 to 3.5."
      )
    };
  }

  function clamp(value, lo, hi) {
    return Math.max(lo, Math.min(hi, value));
  }

  function suggestArrangement(roadWidthM, mountingHeightM) {
    var width = requirePositive("road_width_m", roadWidthM);
    var height = requirePositive("mounting_height_m", mountingHeightM);
    var ratio = width / height;
    if (ratio <= 1.15) {
      return "single_sided";
    }
    if (ratio <= 1.6) {
      return "staggered";
    }
    return "opposite";
  }

  function suggestMountingHeight(roadWidthM, arrangement, targetSOverH) {
    if (arrangement === undefined || arrangement === null || arrangement === "") {
      arrangement = "single_sided";
    }
    if (targetSOverH === undefined || targetSOverH === null) {
      targetSOverH = 3.5;
    }
    var width = requirePositive("road_width_m", roadWidthM);
    var arr = requireOneOf("arrangement", arrangement, HEIGHT_ARRANGEMENTS);
    var ratio = requirePositive("target_s_over_h", targetSOverH);
    var notes = [
      "Indicative practice only — not an EN 13201 or CIE 115 requirement.",
      "Choose height together with luminaire optics, overhang, tilt and site constraints."
    ];
    var raw;
    var height;
    var band;
    var comment;
    if (arr === "single_sided") {
      raw = width * 1.0;
      height = clamp(raw, 6.0, 14.0);
      band = [6.0, 14.0];
      comment = (
        "Single-sided columns on one verge or footway. " +
        "Best when the road is not much wider than the mounting height."
      );
    } else if (arr === "staggered") {
      raw = width * 0.75;
      height = clamp(raw, 6.0, 14.0);
      band = [6.0, 14.0];
      comment = (
        "Staggered columns on both sides, offset by about half a spacing. " +
        "A usual choice for medium-width urban roads."
      );
    } else if (arr === "opposite") {
      raw = width * 0.55;
      height = clamp(raw, 8.0, 15.0);
      band = [8.0, 15.0];
      comment = (
        "Opposite (paired) columns on both sides at the same stations. " +
        "Suited to wider carriageways and multi-lane roads."
      );
    } else {
      raw = width * 0.25;
      height = clamp(raw, 18.0, 45.0);
      band = [18.0, 45.0];
      comment = (
        "High-mast starting height for a large paved width or site dimension. " +
        "Aiming, headframe capacity and lowering gear must be designed separately."
      );
      notes.push(
        "For yards and interchanges, also run the high-mast area calculator " +
        "on the full site rectangle, not only on a road width."
      );
    }
    height = pyRound(height, 1);
    var spacing = pyRound(height * ratio, 1);
    var wH = width / height;
    if (arr !== "high_mast") {
      var layout = checkLayout(spacing, height, width, arr);
      var fi;
      for (fi = 0; fi < layout.flags.length; fi += 1) {
        notes.push(layout.flags[fi]);
      }
    }
    if (arr === "single_sided" && wH > 1.2) {
      comment += " This width is on the high side for single-sided lighting; consider staggered or opposite.";
    }
    if (arr === "staggered" && wH <= 1.0) {
      comment += " At this W/H, single-sided lighting may already be sufficient.";
    }
    return {
      road_width_m: width,
      arrangement: arr,
      suggested_height_m: height,
      typical_band_m: band,
      suggested_spacing_m: spacing,
      spacing_to_height_used: ratio,
      width_to_height: wH,
      arrangement_comment: comment,
      notes: notes
    };
  }

  /* ---- Product category match (v1.1.0) ---------------------------------
   * Navigation helper: maps application + mounting height onto public
   * SOLARTODO category pages. No model selection, no prices, no PV or
   * battery sizing. Mirrors street_lighting_calculator/products.py.
   */
  var PRODUCT_CATEGORIES = {
    "smart-streetlight": { label: "Smart street lights and smart poles", url: "https://solartodo.com/products/smart-streetlight" },
    "solar-streetlight": { label: "Solar street lights (luminaire and pole)", url: "https://solartodo.com/products/solar-streetlight" },
    "led-street-light-head": { label: "LED street light heads (engineering line)", url: "https://mall.solartodo.com/c/led-street-light-head" },
    "sectional-tapered-pole": { label: "Sectional tapered and straight lighting poles", url: "https://mall.solartodo.com/c/sectional-tapered-pole" },
    "smart-pole-configurator": { label: "Configurable smart street light poles (camera, Wi-Fi, display, sensors)", url: "https://mall.solartodo.com/c/smart-street-light" },
    "high-mast-pole": { label: "Auto-raising high-mast pole, 15-30 m (POLE-R51)", url: "https://mall.solartodo.com/p/pole-high-mast" },
    "courtyard-light": { label: "Courtyard and garden lights (engineering line)", url: "https://mall.solartodo.com/c/solar-courtyard-light" }
  };
  var APPLICATIONS = ["road", "conflict_area", "pedestrian", "area"];
  var FAMILY_TO_APPLICATION = { M: "road", C: "conflict_area", P: "pedestrian" };
  var HIGH_MAST_MIN_HEIGHT_M = 15.0;
  var COURTYARD_MAX_HEIGHT_M = 5.0;
  var SOLAR_STREETLIGHT_MAX_HEIGHT_M = 12.0;
  var PRODUCT_NOTE = (
    "Category links for orientation only. Pick the luminaire from its " +
    "photometric data and confirm the layout with a point-by-point " +
    "calculation. No prices, no PV or battery sizing."
  );

  function productMatch(cid, reason) {
    var c = PRODUCT_CATEGORIES[cid];
    return { category_id: cid, label: c.label, url: c.url, reason: reason };
  }

  function suggestProductCategories(application, mountingHeightM) {
    var app = String(application).trim();
    if (Object.prototype.hasOwnProperty.call(FAMILY_TO_APPLICATION, app.toUpperCase())) {
      app = FAMILY_TO_APPLICATION[app.toUpperCase()];
    }
    app = requireOneOf("application", app, APPLICATIONS);
    var h = null;
    if (mountingHeightM !== null && mountingHeightM !== undefined) {
      h = requirePositive("mounting_height_m", mountingHeightM);
    }
    var out = [];
    if (app === "area" || (h !== null && h >= HIGH_MAST_MIN_HEIGHT_M)) {
      out.push(productMatch("high-mast-pole",
        "Large areas and mounting heights from about 15 m are usually lit from high masts."));
      out.push(productMatch("smart-streetlight",
        "The smart-pole range includes 15 m sports-venue high-mast smart poles."));
      if (app !== "area") {
        out.push(productMatch("led-street-light-head",
          "Engineering LED heads for the road sections around the high-mast area."));
      }
    } else if (app === "pedestrian" && (h === null || h <= COURTYARD_MAX_HEIGHT_M)) {
      out.push(productMatch("courtyard-light",
        "Pedestrian (P-class) paths, parks and courtyards at low mounting heights."));
      out.push(productMatch("solar-streetlight",
        "Includes courtyard, pathway and garden luminaires on short poles."));
    } else {
      out.push(productMatch("led-street-light-head",
        "Engineering LED street light heads for poles in the 6-14 m range."));
      out.push(productMatch("sectional-tapered-pole",
        "Tapered or straight poles matching the chosen mounting height."));
      out.push(productMatch("smart-streetlight",
        "Street lights that also carry cameras, Wi-Fi, displays or sensors."));
      if (app === "conflict_area") {
        out.push(productMatch("smart-pole-configurator",
          "Junctions and crossings often add cameras or speakers on the same pole."));
      }
      if (h === null || h <= SOLAR_STREETLIGHT_MAX_HEIGHT_M) {
        out.push(productMatch("solar-streetlight",
          "Stand-alone street lighting where grid cabling is not wanted."));
      }
    }
    return { application: app, mounting_height_m: h, matches: out, note: PRODUCT_NOTE };
  }

  /* ---- Shareable link state (v1.1.0) -----------------------------------
   * encode: {tab: "space", fields: {"s-flux": "18000", ...}} -> "tab=space&s-flux=18000"
   * decode: the reverse; ignores keys that are not safe input ids.
   */
  var SHARE_KEY_RE = /^[a-z][a-z0-9-]{0,31}$/;

  /* Result export (v1.3.0): JSON envelope and CSV (field,value) of the rows shown in the result panel. */
  var EXPORT_SOURCES = ["https://solartodo.com", "https://langlide.com/en/"];
  var PLAIN_NUMBER = /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/;
  function exportEnvelope(rows, meta) {
    meta = meta || {};
    var units = meta.units === "imperial" ? "imperial" : "metric";
    var result = [];
    var i;
    for (i = 0; i < rows.length; i += 1) {
      result.push({ field: String(rows[i][0]), value: rows[i][1] === null || rows[i][1] === undefined ? "" : String(rows[i][1]) });
    }
    return {
      tool: "street-lighting-calculator",
      version: VERSION,
      publisher: "SOLARTODO LIMITED",
      sources: EXPORT_SOURCES.slice(),
      command: meta.command || null,
      units: units,
      result: result,
      preliminary_note: PRELIMINARY_LABEL
    };
  }
  function exportJson(rows, meta) {
    return JSON.stringify(exportEnvelope(rows, meta), null, 2) + "\n";
  }
  function csvCell(value) {
    var t = value === null || value === undefined ? "" : String(value);
    if (t.length && "=+-@\t\r".indexOf(t.charAt(0)) !== -1 && !PLAIN_NUMBER.test(t)) {
      t = "'" + t;   /* neutralise spreadsheet formulas */
    }
    if (/[",\r\n]/.test(t)) {
      t = '"' + t.replace(/"/g, '""') + '"';
    }
    return t;
  }
  function exportCsv(rows, meta) {
    var env = exportEnvelope(rows, meta);
    var lines = [["field", "value"]];
    var keys = ["tool", "version", "publisher", "command", "units"];
    var i;
    for (i = 0; i < keys.length; i += 1) {
      lines.push([keys[i], env[keys[i]]]);
    }
    for (i = 0; i < env.sources.length; i += 1) {
      lines.push(["sources[" + i + "]", env.sources[i]]);
    }
    for (i = 0; i < env.result.length; i += 1) {
      lines.push(["result." + env.result[i].field, env.result[i].value]);
    }
    lines.push(["preliminary_note", env.preliminary_note]);
    return lines.map(function (r) { return r.map(csvCell).join(","); }).join("\r\n") + "\r\n";
  }

  function encodeShareState(state) {
    var parts = [];
    if (state && state.tab) {
      parts.push("tab=" + encodeURIComponent(state.tab));
    }
    var fields = (state && state.fields) || {};
    var keys = Object.keys(fields).sort();
    var i;
    for (i = 0; i < keys.length; i += 1) {
      if (SHARE_KEY_RE.test(keys[i]) && keys[i] !== "tab") {
        parts.push(keys[i] + "=" + encodeURIComponent(String(fields[keys[i]])));
      }
    }
    return parts.join("&");
  }

  function decodeShareState(hash) {
    var text = String(hash || "");
    if (text.charAt(0) === "#" || text.charAt(0) === "?") {
      text = text.slice(1);
    }
    var state = { tab: null, fields: {} };
    if (!text) {
      return state;
    }
    var pairs = text.split("&");
    var i;
    for (i = 0; i < pairs.length; i += 1) {
      var eq = pairs[i].indexOf("=");
      if (eq <= 0) {
        continue;
      }
      var key = pairs[i].slice(0, eq);
      var value;
      try {
        value = decodeURIComponent(pairs[i].slice(eq + 1).replace(/\+/g, " "));
      } catch (e) {
        continue;
      }
      if (value.length > 64) {
        continue;
      }
      if (key === "tab") {
        if (/^[a-z]{1,16}$/.test(value)) {
          state.tab = value;
        }
      } else if (SHARE_KEY_RE.test(key)) {
        state.fields[key] = value;
      }
    }
    return state;
  }

  /* ---- Units: metric / imperial (mirrors street_lighting_calculator/units.py) ---- */
  var M_PER_FT = 0.3048;
  var M2_PER_FT2 = M_PER_FT * M_PER_FT;
  var LX_PER_FC = 1.0 / M2_PER_FT2;
  var KMH_PER_MPH = 1.609344;
  var UNIT_SYSTEMS = ["metric", "imperial"];
  var QUANTITIES = {
    length: { metric: "m", imperial: "ft", perMetric: 1.0 / M_PER_FT },
    area: { metric: "m2", imperial: "ft2", perMetric: 1.0 / M2_PER_FT2 },
    illuminance: { metric: "lx", imperial: "fc", perMetric: 1.0 / LX_PER_FC },
    speed: { metric: "km/h", imperial: "mph", perMetric: 1.0 / KMH_PER_MPH }
  };

  function unitSystem(system) {
    var key = String(system).trim().toLowerCase();
    if (UNIT_SYSTEMS.indexOf(key) === -1) {
      throw new Error("units must be one of: " + UNIT_SYSTEMS.join(", ") + ". Got " + JSON.stringify(system) + ".");
    }
    return key;
  }
  function quantityOf(quantity) {
    if (!Object.prototype.hasOwnProperty.call(QUANTITIES, quantity)) {
      throw new Error("quantity must be one of: " + Object.keys(QUANTITIES).join(", ") + ". Got " + JSON.stringify(quantity) + ".");
    }
    return QUANTITIES[quantity];
  }
  function finiteNumber(value) {
    var v = Number(value);
    if (value === null || value === "" || !isFinite(v)) {
      throw new Error("value must be a finite number, got " + String(value) + ".");
    }
    return v;
  }
  function unitLabel(quantity, system) {
    return quantityOf(quantity)[unitSystem(system)];
  }
  function toMetric(quantity, value, system) {
    var q = quantityOf(quantity);
    var v = finiteNumber(value);
    return unitSystem(system) === "metric" ? v : v / q.perMetric;
  }
  function fromMetric(quantity, value, system) {
    var q = quantityOf(quantity);
    var v = finiteNumber(value);
    return unitSystem(system) === "metric" ? v : v * q.perMetric;
  }

  /* ---- Model library (data: models.js, built from langlide.com/ai/catalog.json) ---- */
  var PRELIMINARY_LABEL = (
    "Preliminary selection reference only; construction must follow " +
    "project-issued construction drawings."
  );
  var MODEL_DOWNLOADS = [
    ["cad_outline_dxf", "CAD outline (DXF)"],
    ["cad_anchor_dxf", "CAD anchor template (DXF)"],
    ["ies", "DIALux / Relux photometry (IES)"],
    ["ifc", "BIM model (IFC4)"]
  ];
  function modelLibrary() {
    var g = typeof globalThis !== "undefined" ? globalThis : (typeof window !== "undefined" ? window : {});
    if (typeof g.SLC_MODELS === "object" && g.SLC_MODELS) {
      return g.SLC_MODELS;
    }
    if (typeof module === "object" && module.exports && typeof require === "function") {
      return require("./models.js");
    }
    return { models: [], source: "", source_generation: "", license: "CC BY 4.0" };
  }
  function listModels(application) {
    var models = modelLibrary().models;
    var out = [];
    var k;
    var app = null;
    if (application !== null && application !== undefined) {
      app = normaliseApplication(application);
      app = app === "conflict_area" ? "road" : app;
    }
    for (k = 0; k < models.length; k += 1) {
      if (app === null || models[k].application === app) {
        out.push(models[k]);
      }
    }
    return out;
  }
  function normaliseApplication(application) {
    var app = String(application).trim();
    if (Object.prototype.hasOwnProperty.call(FAMILY_TO_APPLICATION, app.toUpperCase())) {
      app = FAMILY_TO_APPLICATION[app.toUpperCase()];
    }
    return requireOneOf("application", app, APPLICATIONS);
  }
  function suggestModels(application, mountingHeightM) {
    var app = normaliseApplication(application);
    var h = null;
    if (mountingHeightM !== null && mountingHeightM !== undefined) {
      h = requirePositive("mounting_height_m", mountingHeightM);
    }
    var pool;
    if (h === null) {
      pool = listModels(app);
    } else if (app === "area" || h >= HIGH_MAST_MIN_HEIGHT_M) {
      pool = listModels("area");
    } else if (app === "pedestrian" && h <= COURTYARD_MAX_HEIGHT_M) {
      pool = listModels("pedestrian");
    } else {
      pool = listModels("road");
    }
    var models = pool.slice();
    if (h !== null) {
      models.sort(function (a, b) {
        var da = Math.abs((a.mounting_height_m === null ? h : a.mounting_height_m) - h);
        var db = Math.abs((b.mounting_height_m === null ? h : b.mounting_height_m) - h);
        if (da !== db) { return da - db; }
        return a.code < b.code ? -1 : a.code > b.code ? 1 : 0;
      });
    }
    var lib = modelLibrary();
    return {
      application: app,
      mounting_height_m: h,
      models: models,
      source: lib.source,
      source_generation: lib.source_generation,
      license: lib.license,
      note: PRELIMINARY_LABEL
    };
  }

  var VERSION = "1.3.0";

  return {
    VERSION: VERSION,
    PRODUCT_CATEGORIES: PRODUCT_CATEGORIES,
    DEFAULT_Q0: DEFAULT_Q0,
    STANDARD_NOTE: STANDARD_NOTE,
    CLASS_ORDER: CLASS_ORDER,
    formatG: formatG,
    formatFixed: formatFixed,
    pyRound: pyRound,
    list_classes: listClasses,
    get_lighting_class: getLightingClass,
    luminance_to_approx_illuminance: luminanceToApproxIlluminance,
    suggest_lighting_class: suggestLightingClass,
    average_illuminance: averageIlluminance,
    max_pole_spacing: maxPoleSpacing,
    required_luminous_flux: requiredLuminousFlux,
    luminaires_per_span_for: luminairesPerSpanFor,
    check_layout: checkLayout,
    recommended_spacing: recommendedSpacing,
    spacing_capped_by_ratio: spacingCappedByRatio,
    luminaires_for_area: luminairesForArea,
    suggest_mast_grid: suggestMastGrid,
    suggest_arrangement: suggestArrangement,
    suggest_mounting_height: suggestMountingHeight,
    suggest_product_categories: suggestProductCategories,
    PRELIMINARY_LABEL: PRELIMINARY_LABEL,
    MODEL_DOWNLOADS: MODEL_DOWNLOADS,
    QUANTITIES: QUANTITIES,
    UNIT_SYSTEMS: UNIT_SYSTEMS,
    unit_label: unitLabel,
    to_metric: toMetric,
    from_metric: fromMetric,
    list_models: listModels,
    suggest_models: suggestModels,
    encode_share_state: encodeShareState,
    decode_share_state: decodeShareState,
    export_json: exportJson,
    export_csv: exportCsv
  };
});
