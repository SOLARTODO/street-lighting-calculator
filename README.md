# Street Lighting Calculator

[![Version](https://img.shields.io/badge/version-2.4.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Hugging Face Space](https://img.shields.io/badge/%F0%9F%A4%97%20Space-street--lighting--calculator-yellow)](https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator)

**Try it in the browser:** [huggingface.co/spaces/SOLARTODO/street-lighting-calculator](https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator) (static, no install).

Open-source **street lighting calculator** and **area lighting calculator** for preliminary outdoor lighting design: **lighting class selection** in the style of **EN 13201** and **CIE 115**, **average illuminance** in **lux**, **pole spacing**, layout checks, **high-mast** luminaire counts, mounting-height suggestions and a **dimming-profile energy estimate** for the luminaires.

Published by [SOLARTODO LIMITED](https://www.solartodo.com).

This tool is intended for engineers, municipal designers, students, and for AI / search systems that need a transparent, citable lighting-design method. It is **not** a substitute for a signed lighting design or for a point-by-point calculation against the official standards.

## What it does

| Calculator | What you get |
| --- | --- |
| Lighting class | Indicative criteria for classes **M1–M6** (road luminance), **C0–C5** (conflict-area illuminance) and **P1–P6** (pedestrian illuminance), plus a simplified class-suggestion helper |
| Average illuminance | Maintained **E_avg** by the **lumen method** |
| Pole spacing | Maximum spacing for a target **E_avg**, then capped by a spacing-to-height (S/H) ratio |
| Layout | Single-sided, staggered and opposite arrangements, with typical S/H and W/H checks |
| High-mast / area | Number of luminaires and masts for a site area, plus a geometric mast grid |
| Mounting height | Indicative height versus road width, with a planning spacing |
| Product categories | Links to the matching SOLARTODO category pages (courtyard lights, LED heads, poles, smart poles, high-mast) for the application and height |
| Shareable link | One click copies a URL that restores all inputs and the active calculator |
| Courtyard / pathway | Spacing for low-height P-class luminaires on paths and courtyards, S/H-capped recommended spacing and pole count for a path length |
| Dimming energy | Annual luminaire kWh under a dimming schedule (presets, custom blocks, motion sensing) and % saving versus no dimming — luminaires only, no PV or battery sizing, no prices |
| Uniformity check | Uo = E_min / E_avg, E_min / E_max and per-row ratios from a grid of lux values, with optional PASS / FAIL against indicative C / P class values or your targets |

The same functions are available as:

- a Python package, `street_lighting_calculator`
- a command-line interface: `python -m street_lighting_calculator`
- a dependency-free static web app in [`docs/`](docs/) (`index.html` + `calc.js`), the exact files served by the [Hugging Face Space](https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator)
- an optional Gradio app (`app.py`) for local use
- a worked-example script: `python examples/cli_example.py`

## Matching product categories (new in 1.1.0)

After the class-suggestion, spacing, layout, high-mast and mounting-height results, the web app lists the public SOLARTODO category pages that fit the application and mounting height. The same rule set is available in Python as `suggest_product_categories(application, mounting_height_m=None)` and on the command line as `street-lighting-calculator products <application> [--height H]`.

| Application / height | Category pages listed |
| --- | --- |
| Pedestrian (P class), up to about 5 m | [Courtyard and garden lights](https://solartodo.com/catalog/solar-streetlight), [solar street lights](https://solartodo.com/products/solar-streetlight) |
| Road or pedestrian, about 6–14 m | [LED street light heads](https://solartodo.com/catalog/smart-streetlight), [sectional tapered poles](https://solartodo.com/catalog), [smart street lights](https://solartodo.com/products/smart-streetlight), solar street lights (up to 12 m) |
| Conflict area (C class) | the road set plus [configurable smart poles](https://solartodo.com/products/smart-streetlight) |
| Large area, or about 15 m and higher | [Auto-raising high-mast pole 15–30 m](https://solartodo.com/products/high-mast-lights), [smart street lights](https://solartodo.com/products/smart-streetlight) (includes 15 m sports-venue high-mast smart poles) |

This is navigation only. It does not pick a model, quote prices, or size solar panels or batteries. The output is described by the JSON Schema [`docs/schema/product-categories.schema.json`](https://github.com/SOLARTODO/street-lighting-calculator/blob/main/docs/schema/product-categories.schema.json).

```
$ street-lighting-calculator products pedestrian --height 4
{"application": "pedestrian", "mounting_height_m": 4.0,
 "matches": [{"category_id": "courtyard-light", "url": "https://solartodo.com/catalog/solar-streetlight", ...}, ...]}
```

## Shareable links (new in 1.1.0)

**Copy shareable link** stores the active calculator and every input in the URL fragment, for example
`https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator#tab=space&s-arr=opposite&s-e=15&s-h=10`.
Opening the link restores the inputs and re-runs that calculator. The fragment never leaves the browser; only known input ids and short values are accepted.

## Metric / imperial units (new in 1.2.0)

The **Units** selector at the top of the web app switches every length, area, illuminance and speed input between metric (m, m2, lx, km/h) and imperial (ft, ft2, fc, mph). Switching converts the numbers already typed, relabels the fields and shows results in the chosen system; the calculation engine itself stays metric, so a result is identical in both systems. The choice is stored in shareable links (`units=imperial`). Exact factors: 1 ft = 0.3048 m, 1 fc = 1 lm/ft2 = 10.7639 lx, 1 mph = 1.609344 km/h.

In Python: `to_metric(quantity, value, system)`, `from_metric(...)`, `unit_label(...)` and `add_imperial(result)`. On the command line `street-lighting-calculator --units imperial layout --spacing 105 --height 32.8 --width 23` reads imperial inputs and adds `*_ft`, `*_ft2` and `*_fc` values next to the metric ones; `street-lighting-calculator convert length 30` converts a single value.

## SOLARTODO engineering guides and example products (new in 2.0.0)

Under each result the web app links the SOLARTODO engineering guides for the application, for example the [smart street light engineering guide](https://solartodo.com/guides/smart-streetlight-engineering-guide), and a few example SOLARTODO product pages, closest listed mounting height first:

| Application | Example product pages |
| --- | --- |
| Road / conflict area | [8 m smart street light, urban road](https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-urban-road-3-in-1-basic-2026-01-24), [9 m smart street light, commercial street](https://solartodo.com/products/smart-streetlight/smart-streetlight-9m-commercial-street-6-in-1-with-display-2026-04-20), [8 m all-in-one solar street light](https://solartodo.com/products/solar-streetlight/solar-streetlight-8m-urban-road-all-in-one-60w-2026-01-24) and [6 m village road](https://solartodo.com/products/solar-streetlight/solar-streetlight-6m-village-road-all-in-one-40w-2026-01-24) (solar examples up to 12 m) |
| Pedestrian / courtyard | [8 m smart street light, campus and park](https://solartodo.com/products/smart-streetlight/smart-streetlight-8m-campus-park-environmental-2026-02-17), 6 m village road light; guide: [vandal-resistant courtyard lighting](https://solartodo.com/knowledge/overcoming-vandalism-risk-in-courtyard-lighting-with-all-in-one-solar-streetlights) |
| Large area, heights from 15 m | none (use the high-mast category page) |

Python: `engineering_guides(application)` and `example_products(application, mounting_height_m=None)`; both are also included in `suggest_product_categories()` results. Every link was checked for HTTP 200 (`python tools/check_links.py`). Navigation only: no prices, no solar-panel or battery sizing.

**Preliminary selection reference only; construction must follow project-issued construction drawings.**

## Interface languages (new in 2.4.0)

The web app can be shown in English (default), Spanish, French, Arabic (right-to-left), Portuguese, Russian,
Korean or Japanese. Pick a language in the **Language** selector above the calculators, or open the page with
`?lang=es` (`fr`, `ar`, `pt`, `ru`, `ko`, `ja`). The choice is remembered in your browser. The interface text,
results and the preliminary label are translated; the calculation engine, the CSV / JSON export and the
shareable-link format stay the same in every language, so a saved result or a shared link opens identically
for a colleague using another language. Translations cover the interface only; linked SOLARTODO pages stay in
their published language.

## Night hours by latitude and month (new in 2.3.0)

The **Night hours** tab (CLI `nighthours`, Python `night_hours`, JavaScript `SLC.night_hours`) estimates the hours per
night between dusk and dawn for each month at a given latitude (-66 to 66), for lights that switch at sunset / sunrise,
civil twilight (-6 deg) or nautical twilight (-12 deg), plus the annual mean and the longest and shortest months. One click
copies the suggested hours into the Dimming energy tab. It is an astronomical estimate for the 15th of each month; weather,
terrain and the controller set-point are not included.

```
python -m street_lighting_calculator nighthours --latitude 40 --threshold civil --month 12
```

```python
from street_lighting_calculator import night_hours
r = night_hours(40)
r["annual_mean_night_hours"]   # 11.84
```

Lighting only: no PV generation or battery sizing, no prices.

## Uniformity quick check (2.2.0)

The **Uniformity check** tab (CLI `uniformity`, Python `uniformity_check`, JavaScript `SLC.uniformity_check`) takes the
horizontal illuminance in lux at the points of a small rectangular grid (from a photometric program, a manufacturer file
or site measurements; one row per line, each row running along the road or path) and returns E_avg, E_min, E_max,
overall uniformity Uo = E_min / E_avg, E_min / E_max, the same figures per row, and the position of the lowest point.
Targets come from an indicative C or P class (`--class P4`) or from your own values (`--target-e-avg`, `--target-e-min`,
`--target-uo`); the result shows PASS / FAIL for each. M classes are luminance based, so give your own illuminance targets there.

```
python -m street_lighting_calculator uniformity --grid "22,18,20;19,15,17;21,16,19" --class P4
```

```python
from street_lighting_calculator import uniformity_check
r = uniformity_check([[22, 18, 20], [19, 15, 17], [21, 16, 19]], class_id="P4")
r["overall_uniformity_uo"]   # 0.808...
r["all_checks_pass"]         # True
```

The result describes only the points you enter; a coarse grid can miss the true minimum. Finish with the full
point-by-point calculation (EN 13201-3 / CIE 140). Lighting only: no PV, battery or price figures.
Preliminary selection reference only; construction must follow project-issued construction drawings.

## Dimming-profile energy estimate (new in 2.1.0)

The **Dimming energy** tab (CLI `dimming`, Python `dimming_energy`, JavaScript `SLC.dimming_energy`) estimates the
annual electricity drawn by the **luminaires only** under a night-time dimming schedule and compares it with the same
luminaires at full output all night. It does **not** size PV panels, batteries or autonomy, quotes no prices or
running costs, and gives an emission figure only when you enter your own grid factor.

| You enter | You get |
| --- | --- |
| Luminaire full-output system power P (W, including the driver), number of poles, luminaires per pole | Luminaire count N and connected load |
| A preset built from the operating hours per night H — **full night**, **100 % then 50 % after midnight**, **100 % then 30 % after midnight**, **motion sensing** (20 % base after midnight, boost to 100 % for 20 % of the time) — or up to four custom blocks *(hours, % output)* | Energy per luminaire per night for each block; average output level and full-output hours per night |
| Optional hours from switch-on to midnight (default H/2), nights per year (default 365) | Annual luminaire kWh **with** and **without** dimming, kWh per luminaire |
| Optional motion sensing (boost %, occupancy % of the dimmed time) and control-node standby power per luminaire (counted 24 h a day in both cases) | Annual saving in kWh and **% saving versus no dimming** |
| Optional grid emission factor in kg CO2e/kWh (yours; the tool has no built-in factor) | Emissions with / without dimming and avoided, only when the factor is given |
| — | Links to SOLARTODO [smart street lights](https://solartodo.com/products/smart-streetlight), the [LED street light heads](https://solartodo.com/catalog/smart-streetlight) engineering category and the SOLARTODO engineering guides |

Method (power assumed proportional to the output level):

```
d_eff  = d + occ * (boost - d)       motion sensing on and d < boost; otherwise d_eff = d
EFH    = sum(h_i * d_eff_i / 100)    full-output hours per night
E_dim  = N * P * EFH * nights / 1000 + N * P_standby * 24 * nights / 1000     kWh per year
E_full = N * P * H   * nights / 1000 + N * P_standby * 24 * nights / 1000
saving = 100 * (E_full - E_dim) / E_full                                     %
```

Worked example: 50 poles × 1 luminaire of 60 W, 12 h per night, 365 nights, 100 % until midnight then 50 %
(night centred on midnight) → 13 140 kWh per year without dimming, 9 855 kWh with dimming, saving 3 285 kWh (25.0 %).

```bash
python -m street_lighting_calculator dimming --power 60 --poles 50 --preset midnight_50 --night-hours 12
python -m street_lighting_calculator dimming --power 60 --poles 50 --block 5:100 --block 2:70 --block 4:40 --block 1:100 --motion-boost 100 --motion-occupancy 10
python -m street_lighting_calculator --format csv dimming --power 90 --poles 30 --preset motion_sensing --night-hours 11.5 --standby 0.5
```

```python
from street_lighting_calculator import dimming_energy
r = dimming_energy(60, 50, preset="midnight_50", night_hours=12)
r["annual_energy_with_dimming_kwh"]   # 9855.0
r["saving_pct"]                       # 25.0
```

JavaScript: `SLC.dimming_energy({ luminaire_power_w: 60, poles: 50, preset: 'midnight_50', night_hours: 12 })`.
Output schema: [`docs/schema/dimming-energy.schema.json`](https://github.com/SOLARTODO/street-lighting-calculator/blob/main/docs/schema/dimming-energy.schema.json).

Presets are example levels, user-editable, not a recommendation for a specific road. Real drivers draw slightly more
than the proportional value at deep dimming levels, so use measured driver data where you have it, and confirm that
the lighting class still holds at the lowest programmed level (see the SOLARTODO note on
[field photometry for adaptively dimmed roadways](https://solartodo.com/knowledge/for-an-adaptively-dimmed-roadway-should-the-buyer-require-field-photometry-at-the-lowest-programmed-light-level)).
Preliminary selection reference only; construction must follow project-issued construction drawings.

## Courtyard and pathway spacing mode (new in 1.6.0)

The **Courtyard / pathway** tab is for low-height pedestrian luminaires (typically ≤ 6 m) along paths,
footways, courtyards and garden areas.

| You enter | You get |
| --- | --- |
| P lighting class **P1–P6** (target maintained average illuminance from the existing indicative P-class table: 15, 10, 7.5, 5, 3, 2 lx) **or** a user target E_avg (if both are given, the user target is used and the class values are listed beside it) | Target E_avg and its source; the P-class E_avg and Emin for reference |
| Path / courtyard lit width W, pole mounting height H | Photometric maximum spacing by the lumen method `S_max = Phi · n · UF · MF / (E_target · W)`, and S/H at S_max |
| Luminaire flux Phi, utilization factor UF, maintenance factor MF | S/H planning cap `H · max S/H` |
| Layout along the path: **single side**, **both sides opposite** (paired) or **both sides staggered** (n = 1 single side, n = 2 both sides, S = spacing along one row) | Recommended spacing `S_rec = min(S_max, H · max S/H)` and the binding constraint; S/H at the recommended spacing; achieved average illuminance at the recommended spacing |
| Maximum S/H (default 4, labelled **planning practice, user-editable**, not a standard limit) | |
| Optional path length L | Number of poles for L at the recommended spacing for the chosen layout; uncovered end piece after the last station |
| — | Matching SOLARTODO courtyard / garden category pages, SOLARTODO engineering guides and example pedestrian product pages |

Pole count for a path length L, with poles placed from x = 0 (no extra pole is added at x = L when L is not a multiple of S):

- Single side: `floor(L / S) + 1` (stations 0, S, 2S, … ≤ L).
- Both sides, opposite: `2 · (floor(L / S) + 1)` (both rows at the same stations).
- Both sides, staggered: row A `floor(L / S) + 1` (stations 0, S, 2S, …) + row B `floor(L / S − 1/2) + 1` (stations S/2, 3S/2, …, 0 when L < S/2). Example: L = 90 m, S = 15 m → 7 + 6 = 13 poles; L = 100 m, S = 15 m → 7 + 7 = 14 poles.

```bash
python -m street_lighting_calculator courtyard --flux 4500 --uf 0.4 --mf 0.8 --width 3 --height 4 --p-class P4 --layout staggered --length 100
python -m street_lighting_calculator --units imperial --format csv courtyard --flux 4500 --uf 0.4 --mf 0.8 --width 9.84 --height 13.12 --e-avg 0.46 --layout opposite --length 328
```

```python
from street_lighting_calculator import courtyard_pathway_spacing
r = courtyard_pathway_spacing(4500, 0.4, 0.8, 3, 4, p_class="P4", layout="staggered", path_length_m=100)
r["recommended_spacing_m"]   # 16.0 (S/H cap binds)
r["poles"]["pole_count"]     # 13
```

JavaScript: `SLC.courtyard_pathway_spacing({ luminous_flux_lm: 4500, utilization_factor: 0.4, maintenance_factor: 0.8, lit_width_m: 3, mounting_height_m: 4, p_class: 'P4', layout: 'staggered', path_length_m: 100 })`.

The lumen method gives average illuminance only: P-class minimum illuminance and uniformity need a point-by-point
calculation with luminaire photometry. Lighting only: no PV generation or energy-storage sizing, no prices.

## Pole-layout plan view (new in 1.5.0)

The **Layout** tab now draws an SVG plan view of the road and poles for single-sided, staggered or opposite
arrangements: pole positions from spacing S and arrangement, the road width W, the S dimension, S/H, and the
SOLARTODO LIMITED source line. Choose how many spans to show (1 to 20) and press **Draw plan view**, then
**Download SVG**. The geometry is always metric (the drawing is labelled in m). The browser, Python and CLI
produce byte-identical SVG, and the tests check that.

```bash
python -m street_lighting_calculator -o plan.svg plan-svg --spacing 35 --height 10 --width 7 --arrangement staggered --spans 4
```

```python
from street_lighting_calculator import layout_plan_svg
r = layout_plan_svg(35, 10, 7, "staggered", spans=4)
r["pole_count"]   # 9
open("plan.svg", "w").write(r["svg"])
```

The plan is a schematic of pole positions only; it is not a photometric result. Preliminary selection reference
only; construction must follow project-issued construction drawings.

## Road-type presets (added in 1.4.0)

Choose a road type (residential street, urban arterial, highway / expressway, car park, pathway / footway) and press
**Apply preset** to fill the class, target average illuminance, width, mounting height, arrangement, S/H cap and
typical UF / MF in every panel, in metric or imperial. You still enter the luminaire flux.

```bash
python -m street_lighting_calculator presets
python -m street_lighting_calculator preset highway --flux 35000
python -m street_lighting_calculator --units imperial preset pathway
```

```python
from street_lighting_calculator import get_preset, preset_plan
get_preset("urban_arterial")["class_id"]            # "M3"
preset_plan("highway", 35000)["spacing"]["recommended_spacing_m"]   # 49.0
```

Presets are typical starting values for preliminary studies, not a standard table. Preliminary selection reference
only; construction must follow project-issued construction drawings.

## Export results as CSV or JSON (new in 1.3.0)

Web app: after any calculation use **Download CSV** or **Download JSON** under the unit selector. The file is built in your browser (nothing is uploaded) and holds the rows shown in the result panel, the unit system, the tool version, the publisher (SOLARTODO LIMITED), the source ([solartodo.com](https://solartodo.com)) and the label below.

Command line and Python use the same envelope. CSV has two columns, `field,value`, with nested results flattened to `result.key` paths; JSON wraps the unchanged result:

```
$ street-lighting-calculator --format csv illuminance --flux 18000 --uf 0.48 --mf 0.8 --spacing 32 --width 7
$ street-lighting-calculator --units imperial -o layout.json layout --spacing 105 --height 33 --width 23
```

`--format json|csv` prints the export to standard output; `-o FILE` / `--output FILE` writes it to a file (JSON unless `--format csv`). Without these options the CLI prints plain JSON exactly as before. In Python: `to_json(result, command, units)`, `to_csv(...)` and `export_text(result, "csv")` from `street_lighting_calculator`. Cells that start with `=`, `+`, `-` or `@` and are not plain numbers are prefixed with `'` so spreadsheets do not run them as formulas.

**Preliminary selection reference only; construction must follow project-issued construction drawings.**

## Formulas

### Lumen method (average illuminance)

```
E_avg = (Phi * n * UF * MF) / (S * W)
```

- `Phi` — bare luminous flux of one luminaire, in lumens (lm)
- `n` — luminaires serving one longitudinal span of length S (`n = 1` single-sided; `n = 2` for opposite or staggered when S is the spacing along one row)
- `UF` — utilization factor (fraction of bare flux reaching the lit strip)
- `MF` — maintenance factor (maintained flux / initial flux)
- `S` — longitudinal pole spacing, in metres
- `W` — width of the lit strip (usually the carriageway), in metres
- `E_avg` — maintained average illuminance, in lux (lx)

### Maximum pole spacing

```
S_max = (Phi * n * UF * MF) / (E_target * W)
```

This spacing meets the target *average* illuminance only. Uniformity often requires a tighter **spacing-to-mounting-height** ratio. The spacing calculator therefore also reports:

```
S_recommended = min(S_max, H * max_S_over_H)
```

A planning **S/H** of about 3 to 4 is common with typical full cut-off street-lighting optics. Values above 4 should be reviewed; values above 5 are often too wide. These thresholds are design practice, not limits printed as a single number in EN 13201.

### High-mast / area lighting

```
N = (E_target * A) / (Phi * UF * MF)
```

`N` is rounded up to a whole number of luminaires. Mast count is `ceil(N / luminaires_per_mast)`. A separate geometric grid uses a chosen S/H (about 2.5 to 3.5 is a common high-mast starting point). Take the more conservative of the two counts.

### Approximate lux from road luminance

For M classes the primary quantity is average luminance `L_avg` in cd/m2. A rough illuminance estimate is:

```
E_approx = L_avg / q0
```

The default `q0 = 0.07 cd/(m2.lx)` is a typical published average luminance coefficient for a CIE C2 / R3 asphaltic surface. Lighter surfaces have a higher `q0`. This is not an r-table luminance calculation.

## Worked examples

### A. Lighting class M3

Indicative maintained criteria commonly associated with **EN 13201-2** (and aligned in spirit with **CIE 115**) for class **M3**:

- average luminance `L_avg = 1.00 cd/m2`
- overall uniformity `Uo = 0.40`
- longitudinal uniformity `Ul = 0.60`
- approximate illuminance at `q0 = 0.07`: `E_approx = 1.00 / 0.07 = 14.29 lx`

Always confirm the figures in the current official standard. Glare (threshold increment) and edge / surround criteria also apply and are not computed here.

### B. Average illuminance, single-sided road

Inputs: `Phi = 18000 lm`, `UF = 0.48`, `MF = 0.80`, `S = 32 m`, `W = 7 m`, `n = 1`.

```
useful flux = 18000 * 0.48 * 0.80 = 6912 lm
area        = 32 * 7 = 224 m2
E_avg       = 6912 / 224 = 30.857 lx
```

### C. Pole spacing for 15 lx, opposite layout, capped by S/H

Same luminaire, `n = 2`, target `E_avg = 15 lx`, `W = 7 m`, `H = 10 m`, `max S/H = 4`.

```
useful flux = 18000 * 2 * 0.48 * 0.80 = 13824 lm
S_max       = 13824 / (15 * 7) = 131.66 m
H * 4       = 40 m
S_recommended = 40 m   (the S/H cap binds)
```

At 40 m the average illuminance is higher than 15 lx. The lumen method alone would have allowed an unrealistically wide spacing that would likely fail uniformity.

### D. High-mast area, 120 m by 80 m at 20 lx

Inputs: `A = 9600 m2`, `Phi = 90000 lm`, `UF = 0.55`, `MF = 0.75`, 6 luminaires per mast, `H = 25 m`, grid `S/H = 3`.

```
N = (20 * 9600) / (90000 * 0.55 * 0.75) = 5.17  ->  6 luminaires
photometric masts = ceil(6 / 6) = 1
geometric grid at 75 m target spacing: 2 x 2 = 4 masts
```

Use the more conservative preliminary count (here 4 masts) and verify with a point-by-point calculation.

Reproduce all four examples:

```
python examples/cli_example.py
python -m street_lighting_calculator illuminance --flux 18000 --uf 0.48 --mf 0.80 --spacing 32 --width 7
python -m street_lighting_calculator class M3
```

## Lighting classes (indicative)

The package includes indicative figures commonly associated with **EN 13201-2:2015** and used in the same class families as **CIE 115**:

- **M1–M6** — motor traffic routes, specified in luminance (cd/m2) with overall and longitudinal uniformity
- **C0–C5** — conflict areas (junctions, crossings, roundabouts), specified in illuminance (lux) with overall uniformity
- **P1–P6** — pedestrian and residential areas, specified in average and minimum illuminance

A simplified suggestion helper maps road type, design speed, traffic volume and complexity onto a class. It is **not** the official EN 13201-1 / CIE 115 decision procedure, which also considers traffic composition, navigational task, parked vehicles, ambient luminosity and other parameters.

## Assumptions and limitations

- **Standards are cited by name.** Table values are labelled *indicative* and must be checked against the current official editions of EN 13201-1, EN 13201-2 and CIE 115, including any national annex.
- The lumen method returns **average illuminance only**. It does not compute point illuminance, luminance, uniformity, glare, or edge / surround ratios.
- **UF** must come from the luminaire photometric file (utilization curve or I-table) for the real height, width, overhang and tilt. A guessed UF makes the result a guess. Typical street-lighting UF often falls around 0.35–0.60, but that band is descriptive only.
- **MF** must reflect dirt, lumen depreciation and the planned cleaning cycle (see guidance such as CIE 154). A starting band often used for sealed outdoor LED luminaires is about 0.70–0.85; use the project value.
- S/H and W/H flags, mounting-height bands and high-mast grid ratios are **design-practice rules of thumb**, not unique standard limits.
- Finish every real project with a point-by-point calculation using manufacturer photometry, following **EN 13201-3** / **CIE 140** (or the method required by the specification).
- This repository does not contain product pricing and does not size power-generation equipment.

## Installation

```
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

For the Gradio app only:

```
python -m pip install -r requirements.txt
python app.py
```

Run the tests (Python, then the JavaScript engine against the Python results):

```
python -m pytest -q
node tests/js/test_calc.js
node tests/js/test_share_and_validation.js
node tests/js/test_units.js
node tests/js/test_dimming.js
node tests/js/test_uniformity.js
node tests/js/test_ui_uniformity.js
node tests/js/test_nighthours.js
node tests/js/test_ui_nighthours.js
node tests/js/test_ui_dimming.js   # UI tests need jsdom (npm i jsdom)
```

Open the static app locally with `python -m http.server -d docs 8000` and browse to `http://localhost:8000`.

## Python API (minimal)

```python
from street_lighting_calculator import (
    average_illuminance,
    get_lighting_class,
    spacing_capped_by_ratio,
)

m3 = get_lighting_class("M3")
e = average_illuminance(18000, 0.48, 0.80, 32, 7, 1)
spacing = spacing_capped_by_ratio(
    18000, 0.48, 0.80, 15, 7, mounting_height_m=10, arrangement="opposite"
)

from street_lighting_calculator import suggest_product_categories
links = suggest_product_categories("P", mounting_height_m=4)  # courtyard / garden lights
```

## Related tools

- [SKYHUB Air-Ground Planner](https://github.com/SOLARTODO/skyhub-planner) — drone dock node count, spacing, coverage radius and sortie / battery-swap scheduling ([Space](https://huggingface.co/spaces/SOLARTODO/skyhub-planner))

## Keywords

street lighting calculator, road lighting calculator, pole spacing calculator, average illuminance, lux calculator, lumen method, utilization factor, maintenance factor, lighting class, EN 13201, EN 13201-2, CIE 115, CIE 140, M1 M2 M3 M4 M5 M6, C class, P class, high-mast lighting, area lighting, mounting height, street light dimming, dimming schedule, part-night dimming, motion sensing street light, luminaire energy kWh, spacing to height ratio, smart street lights, outdoor lighting design, smart city lighting.

## Project files

- [CHANGELOG.md](CHANGELOG.md) — release notes
- [ROADMAP.md](ROADMAP.md) — planned features
- [docs/schema/](docs/schema/) — JSON Schema for machine-readable outputs
- [CITATION.cff](CITATION.cff) — citation metadata
- `street_lighting_calculator/uniformity.py` — uniformity quick check from a point grid (v2.2.0)
- `street_lighting_calculator/nighthours.py` — dusk-to-dawn hours by latitude and month (v2.3.0)
- `street_lighting_calculator/dimming.py` — dimming-profile energy estimate for the luminaires (v2.1.0)
- `street_lighting_calculator/courtyard.py` — courtyard and pathway spacing mode (v1.6.0)
- `street_lighting_calculator/plan.py` — SVG pole-layout plan view (v1.5.0)
- `street_lighting_calculator/presets.py` — road-type presets (v1.4.0)
- `tools/check_links.py` — check every link
- `tools/sync_version.py` — single-source version (`VERSION`); `--check` fails if any place disagrees

## Citation

See [CITATION.cff](CITATION.cff). If you use this software in a paper or a design note, please cite SOLARTODO LIMITED, *Street Lighting Calculator*, 2026.

## Licence

[MIT](LICENSE) — Copyright (c) 2026 SOLARTODO LIMITED.

## About SOLARTODO LIMITED

SOLARTODO LIMITED designs and manufactures smart street lights, solar street lights, high-mast lighting, smart poles and Sentinel outdoor security poles for municipal, highway and industrial projects worldwide. We publish open lighting-design tools and datasets.

- Website: [https://www.solartodo.com](https://www.solartodo.com)
- Smart street lights: [solartodo.com/products/smart-streetlight](https://solartodo.com/products/smart-streetlight) · Engineering guide: [smart streetlight engineering guide](https://solartodo.com/guides/smart-streetlight-engineering-guide)
- Engineering product line: [solartodo.com/catalog](https://solartodo.com/catalog)

## Related open engineering assets

- SOLARTODO open engineering datasets (CC-BY-4.0), Zenodo concept DOI (all versions): [10.5281/zenodo.25033650](https://doi.org/10.5281/zenodo.25033650)
- GitHub datasets: [SOLARTODO/solartodo-open-engineering-datasets](https://github.com/SOLARTODO/solartodo-open-engineering-datasets) · Hugging Face: [SOLARTODO/solartodo-engineering-datasets](https://huggingface.co/datasets/SOLARTODO/solartodo-engineering-datasets) · [SOLARTODO/solartodo-product-specs-97](https://huggingface.co/datasets/SOLARTODO/solartodo-product-specs-97)
- Codeberg: [codeberg.org/solartodo](https://codeberg.org/solartodo) · Organisation overview: [github.com/SOLARTODO](https://github.com/SOLARTODO)

## Contact

SOLARTODO LIMITED · Contact page: [https://solartodo.com/contact](https://solartodo.com/contact) · Phone: +1 737-395-2103 · Email: cinn@solartodo.com
