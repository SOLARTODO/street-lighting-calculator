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


  /* ---- SOLARTODO engineering guides and example products (v2.0.0, mirrors products.py) ---- */
  var ENGINEERING_GUIDES = {
    "smart-streetlight-engineering-guide": { label: "SOLARTODO smart street light engineering guide (pole height, spacing, coverage)", url: "https://solartodo.com/guides/smart-streetlight-engineering-guide" },
    "dimmed-roadway-field-photometry": { label: "Adaptively dimmed roadways: field photometry at the lowest programmed light level", url: "https://solartodo.com/knowledge/for-an-adaptively-dimmed-roadway-should-the-buyer-require-field-photometry-at-the-lowest-programmed-light-level" },
    "courtyard-vandal-resistant-lighting": { label: "Courtyard lighting: vandal-resistant all-in-one solar street lights", url: "https://solartodo.com/knowledge/overcoming-vandalism-risk-in-courtyard-lighting-with-all-in-one-solar-streetlights" }
  };
  var EXAMPLE_PRODUCT_IDS = ["smart-streetlight-8m-urban-road", "smart-streetlight-9m-commercial-street", "smart-streetlight-8m-campus-park", "solar-streetlight-6m-village-road", "solar-streetlight-8m-urban-road"];
  var EXAMPLE_PRODUCTS = {
    "smart-streetlight-8m-urban-road": { label: "8 m smart street light, urban road, 3-in-1", url: "https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-urban-road-3-in-1-basic-2026-01-24", mounting_height_m: 8.0, applications: ["road", "conflict_area"] },
    "smart-streetlight-9m-commercial-street": { label: "9 m smart street light, commercial street, 6-in-1 with display", url: "https://solartodo.com/products/smart-streetlight/smart-streetlight-9m-commercial-street-6-in-1-with-display-2026-04-20", mounting_height_m: 9.0, applications: ["road", "conflict_area"] },
    "smart-streetlight-8m-campus-park": { label: "8 m smart street light, campus and park", url: "https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-campus-park-environmental-2026-02-17", mounting_height_m: 8.0, applications: ["pedestrian"] },
    "solar-streetlight-6m-village-road": { label: "6 m all-in-one solar street light, village road", url: "https://solartodo.com/products/solar-streetlight/solar-streetlight-6m-village-road-all-in-one-40w-2026-01-24", mounting_height_m: 6.0, applications: ["road", "pedestrian"] },
    "solar-streetlight-8m-urban-road": { label: "8 m all-in-one solar street light, urban road", url: "https://solartodo.com/products/solar-streetlight/solar-streetlight-8m-urban-road-all-in-one-60w-2026-01-24", mounting_height_m: 8.0, applications: ["road"] }
  };
  var GUIDES_BY_APPLICATION = {
    road: ["smart-streetlight-engineering-guide", "dimmed-roadway-field-photometry"],
    conflict_area: ["smart-streetlight-engineering-guide", "dimmed-roadway-field-photometry"],
    pedestrian: ["smart-streetlight-engineering-guide", "courtyard-vandal-resistant-lighting"],
    area: ["smart-streetlight-engineering-guide"]
  };
  function normaliseApplication(application) {
    var app = String(application).trim();
    if (Object.prototype.hasOwnProperty.call(FAMILY_TO_APPLICATION, app.toUpperCase())) {
      app = FAMILY_TO_APPLICATION[app.toUpperCase()];
    }
    app = app.toLowerCase().replace(/-/g, "_").replace(/ /g, "_");
    return requireOneOf("application", app, APPLICATIONS);
  }
  function engineeringGuides(application) {
    var app = normaliseApplication(application);
    return GUIDES_BY_APPLICATION[app].map(function (g) {
      return { guide_id: g, label: ENGINEERING_GUIDES[g].label, url: ENGINEERING_GUIDES[g].url };
    });
  }
  function exampleProducts(application, mountingHeightM) {
    var app = normaliseApplication(application);
    var h = null;
    if (mountingHeightM !== null && mountingHeightM !== undefined) {
      h = requirePositive("mounting_height_m", mountingHeightM);
    }
    if (app === "area" || (h !== null && h >= HIGH_MAST_MIN_HEIGHT_M)) { return []; }
    var out = [];
    EXAMPLE_PRODUCT_IDS.forEach(function (pid) {
      var p = EXAMPLE_PRODUCTS[pid];
      if (p.applications.indexOf(app) < 0) { return; }
      if (h !== null && pid.indexOf("solar-") === 0 && h > SOLAR_STREETLIGHT_MAX_HEIGHT_M) { return; }
      out.push({ product_id: pid, label: p.label, url: p.url, listed_mounting_height_m: p.mounting_height_m });
    });
    if (h !== null) {
      out.sort(function (a, b) {
        var da = Math.abs(a.listed_mounting_height_m - h), db = Math.abs(b.listed_mounting_height_m - h);
        if (da !== db) { return da - db; }
        return a.product_id < b.product_id ? -1 : a.product_id > b.product_id ? 1 : 0;
      });
    }
    return out;
  }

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
    return { application: app, mounting_height_m: h, matches: out, engineering_guides: engineeringGuides(app), example_products: exampleProducts(app, h), note: PRODUCT_NOTE };
  }

  /* ---- Shareable link state (v1.1.0) -----------------------------------
   * encode: {tab: "space", fields: {"s-flux": "18000", ...}} -> "tab=space&s-flux=18000"
   * decode: the reverse; ignores keys that are not safe input ids.
   */
  var SHARE_KEY_RE = /^[a-z][a-z0-9-]{0,31}$/;

  /* Result export (v1.3.0): JSON envelope and CSV (field,value) of the rows shown in the result panel. */
  var EXPORT_SOURCES = ["https://solartodo.com"];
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

  var PRELIMINARY_LABEL = (
    "Preliminary selection reference only; construction must follow " +
    "project-issued construction drawings."
  );

  /* ---- Road-type presets (v1.4.0, mirrors street_lighting_calculator/presets.py) ---- */
  var PRESET_NOTE = (
    "Typical starting values for a preliminary study, not a standard table. " +
    "Replace them with the project's own class, geometry and luminaire data."
  );
  var PRESET_RAW = {
    residential_street: ["Residential street", "Low-speed access street with light traffic and footways.",
      "road", "P3", 6.0, 5.0, "single_sided", 4.0, 0.45, 0.80, null],
    urban_arterial: ["Urban arterial", "Multi-lane urban road of high traffic importance.",
      "road", "M3", 14.0, 12.0, "opposite", 3.5, 0.50, 0.80, null],
    highway: ["Highway / expressway", "Dual carriageway, high speed, continuous lighting.",
      "road", "M2", 21.0, 14.0, "opposite", 3.5, 0.50, 0.80, null],
    car_park: ["Car park", "Open surface car park lit by poles over the parking bays.",
      "area", "P2", 20.0, 10.0, "opposite", 3.0, 0.45, 0.75, [60.0, 40.0, 2]],
    pathway: ["Pathway / footway", "Pedestrian and cycle path with low-height poles.",
      "pedestrian", "P4", 3.0, 4.0, "single_sided", 4.0, 0.40, 0.80, null]
  };
  var PRESET_IDS = ["residential_street", "urban_arterial", "highway", "car_park", "pathway"];

  function buildPreset(id) {
    var r = PRESET_RAW[id];
    var crit = getLightingClass(r[3]);
    var site = r[10];
    return {
      preset_id: id,
      label: r[0],
      description: r[1],
      application: r[2],
      class_id: r[3],
      class_family: crit.family,
      target_e_avg_lx: pyRound(crit.approximate_illuminance_lx, 1),
      width_m: r[4],
      mounting_height_m: r[5],
      arrangement: r[6],
      luminaires_per_span: LUMINAIRES_PER_SPAN[r[6]],
      max_s_over_h: r[7],
      utilization_factor: r[8],
      maintenance_factor: r[9],
      site_length_m: site ? site[0] : null,
      site_width_m: site ? site[1] : null,
      luminaires_per_mast: site ? site[2] : null,
      note: PRESET_NOTE
    };
  }
  function listPresets() {
    return PRESET_IDS.map(buildPreset);
  }
  function getPreset(presetId) {
    return buildPreset(requireOneOf("preset_id", presetId, PRESET_IDS));
  }
  function presetPlan(presetId, luminousFluxLm) {
    var p = getPreset(presetId);
    var plan = spacingCappedByRatio(luminousFluxLm, p.utilization_factor, p.maintenance_factor,
      p.target_e_avg_lx, p.width_m, p.mounting_height_m, p.arrangement, p.max_s_over_h);
    return {
      preset: p,
      luminous_flux_lm: Number(luminousFluxLm),
      spacing: plan,
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  /* ---- SVG plan view (v1.5.0, mirrors street_lighting_calculator/plan.py) ---- */
  function f1(v) { return Number(v).toFixed(1); }
  function planSpans(spans) {
    if (spans === undefined || spans === null || spans === "") { spans = 4; }
    var n = Number(spans);
    if (typeof spans === "boolean" || !isFinite(n) || Math.floor(n) !== n) {
      throw new Error("spans must be a whole number.");
    }
    if (n < 1 || n > 20) { throw new Error("spans must be between 1 and 20."); }
    return n;
  }
  function planPoles(spacingM, roadWidthM, arrangement, spans) {
    var s = requirePositive("spacing_m", spacingM);
    requirePositive("road_width_m", roadWidthM);
    var arr = requireOneOf("arrangement", arrangement || "single_sided", ARRANGEMENTS);
    var n = planSpans(spans);
    var poles = [];
    var i;
    for (i = 0; i <= n; i += 1) {
      poles.push({ x_m: pyRound(i * s, 3), side: "top" });
      if (arr === "opposite") { poles.push({ x_m: pyRound(i * s, 3), side: "bottom" }); }
    }
    if (arr === "staggered") {
      for (i = 0; i < n; i += 1) { poles.push({ x_m: pyRound(i * s + s / 2, 3), side: "bottom" }); }
    }
    poles.sort(function (a, b) {
      if (a.x_m !== b.x_m) { return a.x_m - b.x_m; }
      return (a.side !== "top" ? 1 : 0) - (b.side !== "top" ? 1 : 0);
    });
    return poles;
  }
  function layoutPlanSvg(spacingM, mountingHeightM, roadWidthM, arrangement, spans) {
    var chk = checkLayout(spacingM, mountingHeightM, roadWidthM, arrangement);
    var n = planSpans(spans);
    var s = chk.spacing_m, w = chk.road_width_m;
    var poles = planPoles(s, w, chk.arrangement, n);
    var length = n * s;
    var k = Math.min(700 / length, 140 / w);
    var roadH = w * k, x0 = 50, y0 = 90;
    var name = chk.arrangement.replace("_", "-");
    var total = f1(y0 + roadH + 120);
    var out = [
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 ' + total + '" role="img" aria-label="Plan view of ' + name + ' pole layout">',
      "<title>Pole layout plan: " + name + ", S = " + f1(s) + " m, W = " + f1(w) + " m</title>",
      '<rect x="0" y="0" width="800" height="' + total + '" fill="#ffffff"/>',
      '<rect x="' + f1(x0) + '" y="' + f1(y0) + '" width="' + f1(length * k) + '" height="' + f1(roadH) + '" fill="#d9dde3" stroke="#555" stroke-width="1"/>',
      '<line x1="' + f1(x0) + '" y1="' + f1(y0 + roadH / 2) + '" x2="' + f1(x0 + length * k) + '" y2="' + f1(y0 + roadH / 2) + '" stroke="#ffffff" stroke-width="2" stroke-dasharray="10 8"/>'
    ];
    poles.forEach(function (p) {
      var cx = x0 + p.x_m * k;
      var cy = p.side === "top" ? y0 - 12 : y0 + roadH + 12;
      out.push('<circle cx="' + f1(cx) + '" cy="' + f1(cy) + '" r="6" fill="#0b5ed7" stroke="#08306b" stroke-width="1.5"/>');
    });
    var dy = y0 + roadH + 40;
    out.push('<line x1="' + f1(x0) + '" y1="' + f1(dy) + '" x2="' + f1(x0 + s * k) + '" y2="' + f1(dy) + '" stroke="#222" stroke-width="1"/>');
    out.push('<text x="' + f1(x0 + s * k / 2) + '" y="' + f1(dy + 18) + '" font-size="14" text-anchor="middle" font-family="sans-serif">S = ' + f1(s) + " m</text>");
    out.push('<text x="' + f1(x0) + '" y="' + f1(y0 - 40) + '" font-size="14" font-family="sans-serif">W = ' + f1(w) + " m, H = " + f1(chk.mounting_height_m) + " m, S/H = " + chk.spacing_to_height.toFixed(2) + "</text>");
    out.push('<text x="' + f1(x0) + '" y="' + f1(dy + 44) + '" font-size="13" font-family="sans-serif">' + name + ", " + poles.length + " poles shown. SOLARTODO LIMITED - solartodo.com</text>");
    out.push('<text x="' + f1(x0) + '" y="' + f1(dy + 64) + '" font-size="11" font-family="sans-serif">' + PRELIMINARY_LABEL + "</text>");
    out.push("</svg>");
    return {
      arrangement: chk.arrangement,
      spans: n,
      scale_px_per_m: pyRound(k, 4),
      pole_count: poles.length,
      poles: poles,
      layout: chk,
      svg: out.join("\n"),
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  /* ---- Courtyard / pathway spacing mode (v1.6.0, mirrors street_lighting_calculator/courtyard.py) ---- */
  var P_CLASSES = ["P1", "P2", "P3", "P4", "P5", "P6"];
  var LAYOUT_ALIASES = {
    single_sided: "single_sided",
    single_side: "single_sided",
    single: "single_sided",
    opposite: "opposite",
    both_sides_opposite: "opposite",
    staggered: "staggered",
    both_sides_staggered: "staggered"
  };
  var TYPICAL_MAX_HEIGHT_M = 6.0;
  var FLOOR_EPS = 1e-9;
  var MAX_S_OVER_H_LABEL = "planning practice, user-editable (not a standard limit)";
  var POLE_COUNT_RULES = {
    single_sided: "floor(L / S) + 1 (one row, stations 0, S, 2S, ... up to L)",
    opposite: "2 * (floor(L / S) + 1) (two rows at the same stations)",
    staggered: "row A floor(L / S) + 1 (stations 0, S, 2S, ...) + row B floor(L / S - 1/2) + 1 (stations S/2, 3S/2, ...; 0 when L < S/2)"
  };
  var COURTYARD_CATEGORY_IDS = ["courtyard-light", "solar-streetlight"];
  var COURTYARD_CATEGORY_REASONS = {
    "courtyard-light": "Courtyard, pathway and garden luminaires on short poles for P-class pedestrian areas.",
    "solar-streetlight": "Includes courtyard, pathway and garden luminaires on short poles."
  };

  function normaliseLayout(layout) {
    var key = String(layout).trim().toLowerCase().replace(/ /g, "_").replace(/-/g, "_");
    if (!Object.prototype.hasOwnProperty.call(LAYOUT_ALIASES, key)) {
      throw new Error(
        "layout must be one of: single_sided, opposite, staggered " +
        "(aliases: single_side, both_sides_opposite, both_sides_staggered). Got " + pyRepr(layout) + "."
      );
    }
    return LAYOUT_ALIASES[key];
  }

  function stations(lengthM, spacingM, startM) {
    if (lengthM + FLOOR_EPS < startM) {
      return 0;
    }
    return Math.floor((lengthM - startM) / spacingM + FLOOR_EPS) + 1;
  }

  function poleCount(pathLengthM, spacingM, layout) {
    if (layout === undefined || layout === null) {
      layout = "single_sided";
    }
    var length = requirePositive("path_length_m", pathLengthM);
    var spacing = requirePositive("spacing_m", spacingM);
    var arr = normaliseLayout(layout);
    var sideA = stations(length, spacing, 0.0);
    var sideB;
    if (arr === "single_sided") {
      sideB = 0;
    } else if (arr === "opposite") {
      sideB = sideA;
    } else {
      sideB = stations(length, spacing, spacing / 2.0);
    }
    var endPiece = length - (sideA - 1) * spacing;
    if (endPiece < FLOOR_EPS) {
      endPiece = 0.0;
    }
    return {
      layout: arr,
      path_length_m: length,
      spacing_m: spacing,
      poles_side_a: sideA,
      poles_side_b: sideB,
      pole_count: sideA + sideB,
      end_piece_m: endPiece,
      rule: POLE_COUNT_RULES[arr]
    };
  }

  function courtyardTarget(pClass, targetEAvgLx) {
    var cls = null;
    if (pClass !== null && pClass !== undefined && String(pClass).trim() !== "") {
      var key = String(pClass).trim().toUpperCase();
      if (P_CLASSES.indexOf(key) === -1) {
        throw new Error("p_class must be a pedestrian class P1-P6, got " + pyRepr(pClass) + ".");
      }
      var c = getLightingClass(key);
      cls = {
        class_id: c.class_id,
        description: c.description,
        average_illuminance_lx: c.average_illuminance_lx,
        minimum_illuminance_lx: c.minimum_illuminance_lx,
        source_note: c.source_note
      };
    }
    var target;
    var source;
    if (targetEAvgLx !== null && targetEAvgLx !== undefined) {
      target = requirePositive("target_e_avg_lx", targetEAvgLx);
      source = "user target E_avg";
      if (cls !== null) {
        source += " (entered by the user; the " + cls.class_id + " class value is listed beside it)";
      }
    } else if (cls !== null) {
      target = Number(cls.average_illuminance_lx);
      source = cls.class_id + " maintained average illuminance (indicative P-class table)";
    } else {
      throw new Error("Give a P lighting class (P1-P6) or a user target E_avg.");
    }
    return {
      target: target,
      target_e_avg_lx: target,
      target_source: source,
      p_class: cls,
      target_minimum_illuminance_lx: cls ? cls.minimum_illuminance_lx : null
    };
  }

  function matchingCourtyardProducts() {
    return COURTYARD_CATEGORY_IDS.map(function (cid) {
      var c = PRODUCT_CATEGORIES[cid];
      return { category_id: cid, label: c.label, url: c.url, reason: COURTYARD_CATEGORY_REASONS[cid] };
    });
  }

  var COURTYARD_ARG_NAMES = [
    "luminous_flux_lm", "utilization_factor", "maintenance_factor", "lit_width_m", "mounting_height_m",
    "p_class", "target_e_avg_lx", "layout", "path_length_m", "max_s_over_h"
  ];
  function courtyardPathwaySpacing(options) {
    var o;
    if (arguments.length > 1 || (arguments.length === 1 && (options === null || typeof options !== "object"))) {
      /* positional call, same argument order as the Python function */
      o = {};
      for (var ai = 0; ai < arguments.length && ai < COURTYARD_ARG_NAMES.length; ai += 1) {
        o[COURTYARD_ARG_NAMES[ai]] = arguments[ai];
      }
    } else {
      o = options || {};
    }
    function pick() {
      var i;
      for (i = 0; i < arguments.length; i += 1) {
        if (o[arguments[i]] !== undefined) {
          return o[arguments[i]];
        }
      }
      return undefined;
    }
    var phi = requirePositive("luminous_flux_lm", pick("luminous_flux_lm", "luminousFluxLm"));
    var uf = requireUnitInterval("utilization_factor", pick("utilization_factor", "utilizationFactor"));
    var mf = requireUnitInterval("maintenance_factor", pick("maintenance_factor", "maintenanceFactor"));
    var width = requirePositive("lit_width_m", pick("lit_width_m", "litWidthM"));
    var height = requirePositive("mounting_height_m", pick("mounting_height_m", "mountingHeightM"));
    var maxRaw = pick("max_s_over_h", "maxSOverH");
    var ratio = requirePositive("max_s_over_h", (maxRaw === undefined || maxRaw === null) ? DEFAULT_REVIEW_S_OVER_H : maxRaw);
    var layoutRaw = pick("layout");
    var arr = normaliseLayout((layoutRaw === undefined || layoutRaw === null) ? "single_sided" : layoutRaw);
    var n = LUMINAIRES_PER_SPAN[arr];
    var pClass = pick("p_class", "pClass");
    var userTarget = pick("target_e_avg_lx", "targetEAvgLx");
    var tinfo = courtyardTarget(pClass === undefined ? null : pClass, userTarget === undefined ? null : userTarget);
    var target = tinfo.target;

    var photo = maxPoleSpacing(phi, uf, mf, target, width, n);
    var sMax = photo.max_spacing_m;
    var cap = height * ratio;
    var sRec;
    var binding;
    if (sMax <= cap) {
      sRec = sMax;
      binding = "average_illuminance";
    } else {
      sRec = cap;
      binding = "spacing_to_height";
    }
    var achieved = averageIlluminance(phi, uf, mf, sRec, width, n).average_illuminance_lx;
    var notes = [
      "The lumen method gives average illuminance only; P-class minimum illuminance " +
      "(Emin) and uniformity need a point-by-point calculation with luminaire photometry.",
      "The maximum S/H of " + formatG(ratio) + " is " + MAX_S_OVER_H_LABEL + "."
    ];
    if (height > TYPICAL_MAX_HEIGHT_M) {
      notes.push(
        "Mounting height " + formatG(height) + " m is above " + formatG(TYPICAL_MAX_HEIGHT_M) + " m; this mode is meant " +
        "for low-height pedestrian luminaires (typically <= 6 m)."
      );
    }
    var lengthRaw = pick("path_length_m", "pathLengthM");
    var poles = null;
    if (lengthRaw !== null && lengthRaw !== undefined) {
      poles = poleCount(lengthRaw, sRec, arr);
    }
    return {
      mode: "courtyard_pathway",
      layout: arr,
      luminaires_per_span: n,
      luminous_flux_lm: phi,
      utilization_factor: uf,
      maintenance_factor: mf,
      lit_width_m: width,
      mounting_height_m: height,
      target_e_avg_lx: target,
      target_source: tinfo.target_source,
      p_class: tinfo.p_class,
      target_minimum_illuminance_lx: tinfo.target_minimum_illuminance_lx,
      photometric_max_spacing_m: sMax,
      s_over_h_at_photometric_max: sMax / height,
      max_s_over_h: ratio,
      max_s_over_h_label: MAX_S_OVER_H_LABEL,
      s_over_h_cap_spacing_m: cap,
      recommended_spacing_m: sRec,
      binding_constraint: binding,
      s_over_h_at_recommended: sRec / height,
      achieved_average_illuminance_lx: achieved,
      poles: poles,
      pole_count_rules: {
        single_sided: POLE_COUNT_RULES.single_sided,
        opposite: POLE_COUNT_RULES.opposite,
        staggered: POLE_COUNT_RULES.staggered
      },
      matching_product_categories: matchingCourtyardProducts(),
      engineering_guides: engineeringGuides("pedestrian"),
      example_products: exampleProducts("pedestrian"),
      formulas: {
        photometric_max_spacing: "S_max = Phi * n * UF * MF / (E_target * W)",
        recommended_spacing: "S_rec = min(S_max, H * max_S_over_H)",
        achieved_average_illuminance: "E_avg = Phi * n * UF * MF / (S_rec * W)"
      },
      notes: notes,
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  /* ---- Dimming-profile energy estimate (v2.1.0, mirrors street_lighting_calculator/dimming.py) ----
   * Luminaire energy only: no PV generation, battery or autonomy sizing, no prices. */
  var DIMMING_PRESETS = ["full_night", "midnight_50", "midnight_30", "motion_sensing"];
  var DIMMING_PRESET_LABELS = {
    full_night: "Full output all night (no dimming)",
    midnight_50: "100 % until midnight, then 50 %",
    midnight_30: "100 % until midnight, then 30 %",
    motion_sensing: "100 % until midnight, then 20 % base with motion boost to 100 % (20 % occupancy)"
  };
  var DIMMING_PRESET_LOW = { midnight_50: 50.0, midnight_30: 30.0, motion_sensing: 20.0 };
  var DIMMING_PRESET_MOTION = { motion_sensing: [100.0, 20.0] };
  var DEFAULT_NIGHTS_PER_YEAR = 365.0;
  var DIM_EPS = 1e-6;
  var DIMMING_CATEGORY_IDS = ["smart-streetlight", "led-street-light-head"];
  var DIMMING_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights with remote dimming schedules and sensors on the pole.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways."
  };
  var DIMMING_METHOD_NOTE = "Power is assumed proportional to the output level. Real drivers draw a little " +
    "more than this at deep dimming levels; use the driver's measured power-versus-level " +
    "data when you have it.";

  function isGiven(v) {
    return v !== null && v !== undefined;
  }
  function requireLevel(name, value) {
    var v = Number(value);
    if (!isGiven(value) || !isFinite(v) || v < 0 || v > 100) {
      throw new Error(name + " must be between 0 and 100 %, got " + pyRepr(value) + ".");
    }
    return v;
  }
  function requireNonNegative(name, value) {
    var v = Number(value);
    if (!isGiven(value) || !isFinite(v) || v < 0) {
      throw new Error(name + " must be zero or a positive number, got " + pyRepr(value) + ".");
    }
    return v;
  }

  function dimmingPreset(preset, nightHours, hoursBeforeMidnight) {
    var key = String(preset).trim().toLowerCase().replace(/-/g, "_").replace(/ /g, "_");
    if (DIMMING_PRESETS.indexOf(key) === -1) {
      throw new Error("preset must be one of: " + DIMMING_PRESETS.join(", ") + ". Got " + pyRepr(preset) + ".");
    }
    var h = requirePositive("night_hours", nightHours);
    if (h > 24) {
      throw new Error("night_hours must be at most 24, got " + pyRepr(nightHours) + ".");
    }
    var hb = isGiven(hoursBeforeMidnight) ? requireNonNegative("hours_before_midnight", hoursBeforeMidnight) : h / 2.0;
    if (hb > h + DIM_EPS) {
      throw new Error("hours_before_midnight must not exceed night_hours.");
    }
    hb = Math.min(hb, h);
    var raw = key === "full_night" ? [[h, 100.0]] : [[hb, 100.0], [h - hb, DIMMING_PRESET_LOW[key]]];
    var blocks = [];
    raw.forEach(function (b) {
      if (b[0] > DIM_EPS) {
        blocks.push({ hours: b[0], level_pct: b[1] });
      }
    });
    var motion = DIMMING_PRESET_MOTION[key] || [null, null];
    return {
      preset: key,
      label: DIMMING_PRESET_LABELS[key],
      night_hours: h,
      hours_before_midnight: hb,
      blocks: blocks,
      motion_boost_pct: motion[0],
      motion_occupancy_pct: motion[1],
      note: "Example levels, user-editable; not a recommendation for a specific road."
    };
  }

  function normaliseBlocks(blocks) {
    if (!blocks || !blocks.length) {
      throw new Error("Give at least one schedule block (hours, level %) or a preset.");
    }
    return blocks.map(function (b, i) {
      var hours = Array.isArray(b) ? b[0] : b.hours;
      var level = Array.isArray(b) ? b[1] : b.level_pct;
      return {
        hours: requirePositive("blocks[" + i + "].hours", hours),
        level_pct: requireLevel("blocks[" + i + "].level_pct", level)
      };
    });
  }

  var DIMMING_ARG_NAMES = [
    "luminaire_power_w", "poles", "luminaires_per_pole", "blocks", "preset", "night_hours",
    "hours_before_midnight", "nights_per_year", "standby_power_w", "motion_boost_pct",
    "motion_occupancy_pct", "emission_factor_kg_per_kwh"
  ];
  function dimmingEnergy(options) {
    var o;
    if (arguments.length > 1 || (arguments.length === 1 && (options === null || typeof options !== "object" || Array.isArray(options)))) {
      /* positional call, same argument order as the Python function */
      o = {};
      for (var ai = 0; ai < arguments.length && ai < DIMMING_ARG_NAMES.length; ai += 1) {
        o[DIMMING_ARG_NAMES[ai]] = arguments[ai];
      }
    } else {
      o = options || {};
    }
    var p = requirePositive("luminaire_power_w", o.luminaire_power_w);
    var nPoles = requirePositive("poles", o.poles);
    var perPole = requirePositive("luminaires_per_pole", isGiven(o.luminaires_per_pole) ? o.luminaires_per_pole : 1);
    if (nPoles !== Math.floor(nPoles) || perPole !== Math.floor(perPole)) {
      throw new Error("poles and luminaires_per_pole must be whole numbers.");
    }
    var nLum = nPoles * perPole;
    var nights = requirePositive("nights_per_year", isGiven(o.nights_per_year) ? o.nights_per_year : DEFAULT_NIGHTS_PER_YEAR);
    if (nights > 366) {
      throw new Error("nights_per_year must be at most 366, got " + pyRepr(o.nights_per_year) + ".");
    }
    var standby = requireNonNegative("standby_power_w", isGiven(o.standby_power_w) ? o.standby_power_w : 0.0);
    var boostRaw = o.motion_boost_pct;
    var occRaw = o.motion_occupancy_pct;
    var presetInfo = null;
    var sched;
    var hasBlocks = o.blocks && o.blocks.length;
    if (isGiven(o.preset) && String(o.preset).trim() !== "") {
      if (hasBlocks) {
        throw new Error("Give either a preset or schedule blocks, not both.");
      }
      if (!isGiven(o.night_hours)) {
        throw new Error("A preset needs the operating hours per night (night_hours).");
      }
      presetInfo = dimmingPreset(o.preset, o.night_hours, o.hours_before_midnight);
      sched = presetInfo.blocks;
      if (!isGiven(boostRaw) && !isGiven(occRaw)) {
        boostRaw = presetInfo.motion_boost_pct;
        occRaw = presetInfo.motion_occupancy_pct;
      }
    } else {
      sched = normaliseBlocks(o.blocks);
    }
    var hTotal = 0;
    sched.forEach(function (b) { hTotal += b.hours; });
    if (hTotal > 24 + DIM_EPS) {
      throw new Error("Schedule blocks add up to " + formatG(hTotal) + " h; a night cannot exceed 24 h.");
    }
    if (presetInfo === null && isGiven(o.night_hours)) {
      var nh = requirePositive("night_hours", o.night_hours);
      if (Math.abs(nh - hTotal) > DIM_EPS) {
        throw new Error("Schedule blocks add up to " + formatG(hTotal) + " h but night_hours is " + formatG(nh) + " h; make them equal.");
      }
    }
    var motion = null;
    if (isGiven(boostRaw) || isGiven(occRaw)) {
      if (!isGiven(boostRaw) || !isGiven(occRaw)) {
        throw new Error("Motion sensing needs both motion_boost_pct and motion_occupancy_pct.");
      }
      motion = { boost_pct: requireLevel("motion_boost_pct", boostRaw), occupancy_pct: requireLevel("motion_occupancy_pct", occRaw) };
    }
    var efh = 0;
    var rows = sched.map(function (b) {
      var d = b.level_pct;
      var dEff = d;
      if (motion !== null && d < motion.boost_pct) {
        dEff = d + motion.occupancy_pct / 100.0 * (motion.boost_pct - d);
      }
      var eH = b.hours * dEff / 100.0;
      efh += eH;
      return { hours: b.hours, level_pct: d, effective_level_pct: dEff, energy_per_luminaire_wh_per_night: p * eH };
    });
    var eDim = nLum * p * efh * nights / 1000.0;
    var eFull = nLum * p * hTotal * nights / 1000.0;
    var eSb = nLum * standby * 24.0 * nights / 1000.0;
    var totalDim = eDim + eSb;
    var totalFull = eFull + eSb;
    var saving = totalFull - totalDim;
    var savingPct = totalFull > 0 ? 100.0 * saving / totalFull : 0.0;
    var emissions = null;
    if (isGiven(o.emission_factor_kg_per_kwh)) {
      var ef = requireNonNegative("emission_factor_kg_per_kwh", o.emission_factor_kg_per_kwh);
      emissions = {
        emission_factor_kg_per_kwh: ef,
        factor_source: "entered by the user",
        annual_kg_with_dimming: totalDim * ef,
        annual_kg_without_dimming: totalFull * ef,
        annual_kg_avoided: saving * ef
      };
    }
    var notes = [DIMMING_METHOD_NOTE];
    if (rows.some(function (r) { return r.level_pct < 100; })) {
      notes.push("Check that the lighting class still holds at the lowest programmed level " +
        "(see the SOLARTODO note on field photometry for adaptively dimmed roadways).");
    }
    if (standby > 0) {
      notes.push("Standby power is counted 24 h a day in both cases, so it lowers the percentage saving.");
    }
    notes.push("Luminaire energy only: no PV generation, battery or autonomy sizing, no prices or running costs.");
    return {
      mode: "dimming_energy",
      luminaire_power_w: p,
      poles: nPoles,
      luminaires_per_pole: perPole,
      luminaire_count: nLum,
      connected_load_kw: nLum * p / 1000.0,
      night_hours: hTotal,
      nights_per_year: nights,
      annual_operating_hours: hTotal * nights,
      preset: presetInfo,
      blocks: rows,
      motion_sensing: motion,
      standby_power_w: standby,
      equivalent_full_output_hours_per_night: efh,
      average_output_level_pct: 100.0 * efh / hTotal,
      annual_energy_per_luminaire_kwh: totalDim / nLum,
      annual_energy_with_dimming_kwh: totalDim,
      annual_energy_without_dimming_kwh: totalFull,
      annual_standby_energy_kwh: eSb,
      annual_saving_kwh: saving,
      saving_pct: savingPct,
      emissions: emissions,
      matching_product_categories: DIMMING_CATEGORY_IDS.map(function (cid) {
        return { category_id: cid, label: PRODUCT_CATEGORIES[cid].label, url: PRODUCT_CATEGORIES[cid].url, reason: DIMMING_CATEGORY_REASONS[cid] };
      }),
      engineering_guides: engineeringGuides("road"),
      formulas: {
        effective_level: "d_eff = d + occ * (boost - d) when motion sensing is on and d < boost, else d",
        equivalent_full_output_hours: "EFH = sum(h_i * d_eff_i / 100)",
        energy_with_dimming: "E_dim = N * P * EFH * nights / 1000 + N * P_standby * 24 * nights / 1000",
        energy_without_dimming: "E_full = N * P * H * nights / 1000 + N * P_standby * 24 * nights / 1000",
        saving_pct: "100 * (E_full - E_dim) / E_full"
      },
      notes: notes,
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  /* ---- Uniformity quick check from a point grid (v2.2.0, mirrors street_lighting_calculator/uniformity.py) ---- */
  var UNIFORMITY_MAX_POINTS = 2500;
  var UNIFORMITY_CATEGORY_IDS = ["smart-streetlight", "led-street-light-head"];
  var UNIFORMITY_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights for roads and pathways; ask for the photometric file to run the full point-by-point check.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways."
  };
  var UNIFORMITY_METHOD_NOTE = "Uo and the other ratios come only from the points you entered. A coarse grid can " +
    "miss the true minimum; use the point density required by EN 13201-3 / CIE 140 " +
    "for the final check.";

  function parseGrid(text) {
    var rows = [];
    String(text).replace(/\r/g, "\n").split("\n").forEach(function (line) {
      var parts = line.trim().split(/[,;\s]+/).filter(function (x) { return x !== ""; });
      if (!parts.length) { return; }
      var nums = parts.map(function (x) { return /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/.test(x) ? parseFloat(x) : NaN; });
      if (nums.some(function (v) { return isNaN(v); })) {
        throw new Error("Grid values must be numbers, got " + pyRepr(line.trim()) + ".");
      }
      rows.push(nums);
    });
    return rows;
  }

  var UNIFORMITY_ARG_NAMES = ["grid", "class_id", "e_avg_target_lx", "e_min_target_lx", "uo_target"];
  function uniformityCheck(options) {
    var o;
    if (arguments.length > 1 || (arguments.length === 1 && (options === null || typeof options !== "object" || Array.isArray(options)))) {
      o = {};
      for (var ai = 0; ai < arguments.length && ai < UNIFORMITY_ARG_NAMES.length; ai += 1) {
        o[UNIFORMITY_ARG_NAMES[ai]] = arguments[ai];
      }
    } else {
      o = options || {};
    }
    var grid = o.grid;
    if (typeof grid === "string") { grid = parseGrid(grid); }
    var rows = (grid || []).map(function (r) { return r.map(Number); });
    if (!rows.length || !rows.every(function (r) { return r.length > 0; })) {
      throw new Error("Give at least one row of illuminance values.");
    }
    var width = rows[0].length;
    if (rows.some(function (r) { return r.length !== width; })) {
      throw new Error("Every grid row must have the same number of values.");
    }
    var n = rows.length * width;
    if (n < 2) { throw new Error("Give at least two points."); }
    if (n > UNIFORMITY_MAX_POINTS) {
      throw new Error("At most " + UNIFORMITY_MAX_POINTS + " points are supported, got " + n + ".");
    }
    var flat = [];
    rows.forEach(function (r) {
      r.forEach(function (v) {
        if (!isFinite(v) || v < 0) {
          throw new Error("Illuminance values must be zero or positive numbers, got " + pyRepr(v) + ".");
        }
        flat.push(v);
      });
    });
    var sum = 0, eMin = flat[0], eMax = flat[0];
    flat.forEach(function (v) { sum += v; if (v < eMin) { eMin = v; } if (v > eMax) { eMax = v; } });
    var eAvg = sum / n;
    if (eAvg <= 0) { throw new Error("All values are zero; enter the illuminance at each point."); }
    var uo = eMin / eAvg;
    var lowRow = 0, lowCol = 0, i, j;
    outer:
    for (i = 0; i < rows.length; i += 1) {
      for (j = 0; j < width; j += 1) {
        if (rows[i][j] === eMin) { lowRow = i + 1; lowCol = j + 1; break outer; }
      }
    }
    var rowStats = rows.map(function (r, idx) {
      var lo = Math.min.apply(null, r), hi = Math.max.apply(null, r), s = 0;
      r.forEach(function (v) { s += v; });
      return { row: idx + 1, e_min_lx: lo, e_avg_lx: s / r.length, e_max_lx: hi, min_over_max: hi > 0 ? lo / hi : 0.0 };
    });
    var eAvgT = isGiven(o.e_avg_target_lx) ? o.e_avg_target_lx : null;
    var eMinT = isGiven(o.e_min_target_lx) ? o.e_min_target_lx : null;
    var uoT = isGiven(o.uo_target) ? o.uo_target : null;
    var classId = null;
    var noteClass = null;
    if (isGiven(o.class_id) && String(o.class_id) !== "") {
      var crit = getLightingClass(o.class_id);
      if (crit.family === "M") {
        throw new Error("M classes are luminance based; choose a C or P class or enter your own illuminance targets.");
      }
      classId = crit.class_id;
      noteClass = crit.source_note;
      if (eAvgT === null) { eAvgT = crit.average_illuminance_lx; }
      if (eMinT === null) { eMinT = crit.minimum_illuminance_lx; }
      if (uoT === null) { uoT = crit.overall_uniformity_uo; }
    }
    [["e_avg_target_lx", eAvgT], ["e_min_target_lx", eMinT], ["uo_target", uoT]].forEach(function (pair) {
      if (pair[1] !== null && (!isFinite(Number(pair[1])) || Number(pair[1]) <= 0)) {
        throw new Error(pair[0] + " must be a positive number, got " + pyRepr(pair[1]) + ".");
      }
    });
    if (uoT !== null && Number(uoT) > 1) {
      throw new Error("uo_target must be at most 1, got " + pyRepr(uoT) + ".");
    }
    var checks = [];
    if (eAvgT !== null) { checks.push({ name: "E_avg", value: eAvg, target: Number(eAvgT), relation: ">=", unit: "lx", pass: eAvg >= Number(eAvgT) }); }
    if (eMinT !== null) { checks.push({ name: "E_min", value: eMin, target: Number(eMinT), relation: ">=", unit: "lx", pass: eMin >= Number(eMinT) }); }
    if (uoT !== null) { checks.push({ name: "Uo", value: uo, target: Number(uoT), relation: ">=", unit: "", pass: uo >= Number(uoT) }); }
    var overall = checks.length ? checks.every(function (c) { return c.pass; }) : null;
    var notes = [UNIFORMITY_METHOD_NOTE];
    if (noteClass !== null) { notes.push(noteClass); }
    if (n < 9) { notes.push("Fewer than 9 points: treat the ratios as a rough indication only."); }
    if (checks.length) { notes.push("Pass / fail compares the entered points with indicative targets only."); }
    notes.push("Lighting only: no PV generation, battery or autonomy sizing, no prices.");
    return {
      mode: "uniformity_check",
      rows: rows.length,
      columns: width,
      points: n,
      e_avg_lx: eAvg,
      e_min_lx: eMin,
      e_max_lx: eMax,
      overall_uniformity_uo: uo,
      min_over_max: eMin / eMax,
      lowest_point: { row: lowRow, column: lowCol },
      row_stats: rowStats,
      lighting_class: classId,
      checks: checks,
      all_checks_pass: overall,
      matching_product_categories: UNIFORMITY_CATEGORY_IDS.map(function (cid) {
        return { category_id: cid, label: PRODUCT_CATEGORIES[cid].label, url: PRODUCT_CATEGORIES[cid].url, reason: UNIFORMITY_CATEGORY_REASONS[cid] };
      }),
      engineering_guides: engineeringGuides("road"),
      formulas: { e_avg: "E_avg = sum(E_i) / n", uo: "Uo = E_min / E_avg", min_over_max: "E_min / E_max" },
      notes: notes,
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  /* ---- Dusk-to-dawn operating hours by latitude and month (v2.3.0, mirrors street_lighting_calculator/nighthours.py) ---- */
  var NH_THRESHOLDS = { sunset: -0.833, civil: -6.0, nautical: -12.0 };
  var NH_THRESHOLD_LABELS = {
    sunset: "Sunset / sunrise (sun centre 0.833 deg below the horizon)",
    civil: "Civil twilight (sun 6 deg below the horizon)",
    nautical: "Nautical twilight (sun 12 deg below the horizon)"
  };
  var NH_MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var NH_MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  var NH_CATEGORY_IDS = ["smart-streetlight", "led-street-light-head"];
  var NH_CATEGORY_REASONS = {
    "smart-streetlight": "Smart street lights with dimming control for roads and pathways.",
    "led-street-light-head": "Engineering LED street light heads for roads and pathways."
  };
  var NH_METHOD_NOTE = "Astronomical estimate for the 15th of each month: no weather, terrain, buildings or time-zone offsets. " +
    "Real switching follows the photocell or controller set-point.";

  function nightLength(latDeg, monthIndex, h0Deg) {
    var n = 15, i;
    for (i = 0; i < monthIndex; i += 1) { n += NH_MONTH_DAYS[i]; }
    var delta = (23.44 * Math.PI / 180) * Math.sin(2.0 * Math.PI * (284 + n) / 365.0);
    var phi = latDeg * Math.PI / 180;
    var c = (Math.sin(h0Deg * Math.PI / 180) - Math.sin(phi) * Math.sin(delta)) / (Math.cos(phi) * Math.cos(delta));
    if (c >= 1.0) { return 24.0; }
    if (c <= -1.0) { return 0.0; }
    var day = 2.0 * (Math.acos(c) * 180 / Math.PI) / 15.0;
    return 24.0 - day;
  }

  function nightHours(latitudeDeg, threshold, month) {
    if (latitudeDeg !== null && typeof latitudeDeg === "object") {
      var o = latitudeDeg;
      latitudeDeg = o.latitude_deg; threshold = o.threshold; month = o.month;
    }
    if (threshold === undefined || threshold === null || threshold === "") { threshold = "sunset"; }
    var lat = (latitudeDeg === null || latitudeDeg === undefined || latitudeDeg === "") ? NaN : Number(latitudeDeg);
    if (!isFinite(lat)) { throw new Error("latitude_deg must be a number, got " + pyRepr(latitudeDeg) + "."); }
    if (Math.abs(lat) > 66.0) {
      throw new Error("latitude_deg must be between -66 and 66 (polar regions are not covered), got " + pyRepr(latitudeDeg) + ".");
    }
    var key = String(threshold).trim().toLowerCase().replace(/[ -]/g, "_");
    if (!NH_THRESHOLDS.hasOwnProperty(key)) {
      throw new Error("threshold must be one of: sunset, civil, nautical. Got " + pyRepr(threshold) + ".");
    }
    var mo = null;
    if (month !== undefined && month !== null && month !== "") {
      var mn = Number(month);
      if (typeof month === "boolean" || !isFinite(mn) || Math.floor(mn) !== mn || mn < 1 || mn > 12) {
        throw new Error("month must be a whole number from 1 to 12, got " + pyRepr(month) + ".");
      }
      mo = mn;
    }
    var h0 = NH_THRESHOLDS[key], months = [], total = 0, i;
    for (i = 0; i < 12; i += 1) {
      var t = nightLength(lat, i, h0);
      total += t * NH_MONTH_DAYS[i];
      months.push({ month: i + 1, name: NH_MONTH_NAMES[i], days: NH_MONTH_DAYS[i], night_hours: pyRound(t, 3) });
    }
    var mean = total / 365.0;
    var longest = months[0], shortest = months[0];
    months.forEach(function (m) {
      if (m.night_hours > longest.night_hours) { longest = m; }
      if (m.night_hours < shortest.night_hours) { shortest = m; }
    });
    var selected = mo ? months[mo - 1] : null;
    return {
      mode: "night_hours",
      latitude_deg: lat,
      threshold: key,
      threshold_label: NH_THRESHOLD_LABELS[key],
      sun_elevation_deg: h0,
      months: months,
      annual_mean_night_hours: pyRound(mean, 3),
      annual_night_hours_total: pyRound(total, 1),
      longest_month: { name: longest.name, night_hours: longest.night_hours },
      shortest_month: { name: shortest.name, night_hours: shortest.night_hours },
      selected_month: selected,
      suggested_dimming_night_hours: pyRound(selected ? selected.night_hours : mean, 2),
      matching_product_categories: NH_CATEGORY_IDS.map(function (cid) {
        return { category_id: cid, label: PRODUCT_CATEGORIES[cid].label, url: PRODUCT_CATEGORIES[cid].url, reason: NH_CATEGORY_REASONS[cid] };
      }),
      engineering_guides: engineeringGuides("road"),
      formulas: {
        declination: "delta = 23.44 deg * sin(360 deg * (284 + N) / 365)",
        hour_angle: "cos(w0) = (sin(h0) - sin(phi) sin(delta)) / (cos(phi) cos(delta))",
        night: "T = 24 - 2 * w0 / 15 deg per hour"
      },
      notes: [
        NH_METHOD_NOTE,
        "Use the annual mean or one month as 'operating hours per night' in the dimming estimate.",
        "Lighting only: no PV generation, battery or autonomy sizing, no prices."
      ],
      preliminary_note: PRELIMINARY_LABEL
    };
  }

  var VERSION = "2.3.0";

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
    QUANTITIES: QUANTITIES,
    UNIT_SYSTEMS: UNIT_SYSTEMS,
    unit_label: unitLabel,
    to_metric: toMetric,
    from_metric: fromMetric,
    engineering_guides: engineeringGuides,
    example_products: exampleProducts,
    ENGINEERING_GUIDES: ENGINEERING_GUIDES,
    EXAMPLE_PRODUCTS: EXAMPLE_PRODUCTS,
    list_presets: listPresets,
    get_preset: getPreset,
    preset_plan: presetPlan,
    plan_poles: planPoles,
    layout_plan_svg: layoutPlanSvg,
    courtyard_pathway_spacing: courtyardPathwaySpacing,
    pole_count: poleCount,
    dimming_energy: dimmingEnergy,
    dimming_preset: dimmingPreset,
    uniformity_check: uniformityCheck,
    night_hours: nightHours,
    parse_grid: parseGrid,
    DIMMING_PRESETS: DIMMING_PRESETS,
    P_CLASSES: P_CLASSES,
    encode_share_state: encodeShareState,
    decode_share_state: decodeShareState,
    export_json: exportJson,
    export_csv: exportCsv
  };
});
