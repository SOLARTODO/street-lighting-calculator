# Street Lighting Calculator

[![Version](https://img.shields.io/badge/version-1.3.0-blue)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Hugging Face Space](https://img.shields.io/badge/%F0%9F%A4%97%20Space-street--lighting--calculator-yellow)](https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator)

**Try it in the browser:** [huggingface.co/spaces/SOLARTODO/street-lighting-calculator](https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator) (static, no install).

Open-source **street lighting calculator** and **area lighting calculator** for preliminary outdoor lighting design: **lighting class selection** in the style of **EN 13201** and **CIE 115**, **average illuminance** in **lux**, **pole spacing**, layout checks, **high-mast** luminaire counts, and mounting-height suggestions.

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
| Pedestrian (P class), up to about 5 m | [Courtyard and garden lights](https://mall.solartodo.com/c/solar-courtyard-light), [solar street lights](https://solartodo.com/products/solar-streetlight) |
| Road or pedestrian, about 6–14 m | [LED street light heads](https://mall.solartodo.com/c/led-street-light-head), [sectional tapered poles](https://mall.solartodo.com/c/sectional-tapered-pole), [smart street lights](https://solartodo.com/products/smart-streetlight), solar street lights (up to 12 m) |
| Conflict area (C class) | the road set plus [configurable smart poles](https://mall.solartodo.com/c/smart-street-light) |
| Large area, or about 15 m and higher | [Auto-raising high-mast pole 15–30 m](https://mall.solartodo.com/p/pole-high-mast), [smart street lights](https://solartodo.com/products/smart-streetlight) (includes 15 m sports-venue high-mast smart poles) |

This is navigation only. It does not pick a model, quote prices, or size solar panels or batteries. The output is described by the JSON Schema [`docs/schema/product-categories.schema.json`](https://github.com/SOLARTODO/street-lighting-calculator/blob/main/docs/schema/product-categories.schema.json).

```
$ street-lighting-calculator products pedestrian --height 4
{"application": "pedestrian", "mounting_height_m": 4.0,
 "matches": [{"category_id": "courtyard-light", "url": "https://mall.solartodo.com/c/solar-courtyard-light", ...}, ...]}
```

## Shareable links (new in 1.1.0)

**Copy shareable link** stores the active calculator and every input in the URL fragment, for example
`https://huggingface.co/spaces/SOLARTODO/street-lighting-calculator#tab=space&s-arr=opposite&s-e=15&s-h=10`.
Opening the link restores the inputs and re-runs that calculator. The fragment never leaves the browser; only known input ids and short values are accepted.

## Metric / imperial units (new in 1.2.0)

The **Units** selector at the top of the web app switches every length, area, illuminance and speed input between metric (m, m2, lx, km/h) and imperial (ft, ft2, fc, mph). Switching converts the numbers already typed, relabels the fields and shows results in the chosen system; the calculation engine itself stays metric, so a result is identical in both systems. The choice is stored in shareable links (`units=imperial`). Exact factors: 1 ft = 0.3048 m, 1 fc = 1 lm/ft2 = 10.7639 lx, 1 mph = 1.609344 km/h.

In Python: `to_metric(quantity, value, system)`, `from_metric(...)`, `unit_label(...)` and `add_imperial(result)`. On the command line `street-lighting-calculator --units imperial layout --spacing 105 --height 32.8 --width 23` reads imperial inputs and adds `*_ft`, `*_ft2` and `*_fc` values next to the metric ones; `street-lighting-calculator convert length 30` converts a single value.

## Model library with CAD, IES and IFC downloads (new in 1.2.0)

Under each result the web app lists LANGLIDE street, high-mast and pedestrian lighting models for the application and mounting height, closest listed height first, with direct downloads where the product JSON provides them: **CAD DXF** (outline and anchor template), **DIALux / Relux IES photometry** and **IFC4 BIM**. Every link was checked for HTTP 200 when the library was built, and product pages use the English path `https://langlide.com/en/products/...`. Python: `suggest_models(application, mounting_height_m=None)`; command line: `street-lighting-calculator models road --height 9`.

The 14 models (generation 66 of [langlide.com/ai/catalog.json](https://langlide.com/ai/catalog.json), retrieved 2026-12-04) carry technical fields only: listed mounting height, luminous efficacy, optical distribution, beam angle, ULOR and CRI. No prices, and no solar-panel or battery data. Rebuild with `python tools/build_models.py --date YYYY-MM-DD`; check every link in the repository with `python tools/check_links.py`. Data licence: CC BY 4.0 (attribution: SOLARTODO LIMITED, <https://solartodo.com>, <https://langlide.com/en/>).

**Preliminary selection reference only; construction must follow project-issued construction drawings.**

## Export results as CSV or JSON (new in 1.3.0)

Web app: after any calculation use **Download CSV** or **Download JSON** under the unit selector. The file is built in your browser (nothing is uploaded) and holds the rows shown in the result panel, the unit system, the tool version, the publisher (SOLARTODO LIMITED), the sources ([solartodo.com](https://solartodo.com), [langlide.com/en/](https://langlide.com/en/)) and the label below.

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

## Keywords

street lighting calculator, road lighting calculator, pole spacing calculator, average illuminance, lux calculator, lumen method, utilization factor, maintenance factor, lighting class, EN 13201, EN 13201-2, CIE 115, CIE 140, M1 M2 M3 M4 M5 M6, C class, P class, high-mast lighting, area lighting, mounting height, spacing to height ratio, smart street lights, outdoor lighting design, smart city lighting.

## Project files

- [CHANGELOG.md](CHANGELOG.md) — release notes
- [ROADMAP.md](ROADMAP.md) — planned features
- [docs/schema/](docs/schema/) — JSON Schema for machine-readable outputs
- [CITATION.cff](CITATION.cff) — citation metadata
- `tools/build_models.py`, `tools/check_links.py` — rebuild the model library, check every link

## Citation

See [CITATION.cff](CITATION.cff). If you use this software in a paper or a design note, please cite SOLARTODO LIMITED, *Street Lighting Calculator*, 2026.

## Licence

Code: [MIT](LICENSE) — Copyright (c) 2026 SOLARTODO LIMITED. Model-library data (`street_lighting_calculator/data/models.json`, `docs/models.js`): CC BY 4.0, SOLARTODO LIMITED / LANGLIDE.

## About SOLARTODO LIMITED

SOLARTODO LIMITED designs and manufactures smart street lights, solar street lights, high-mast lighting, smart poles and Sentinel outdoor security poles for municipal, highway and industrial projects worldwide. We publish open lighting-design tools and datasets.

- Website: [https://www.solartodo.com](https://www.solartodo.com)
- Smart street lights: [solartodo.com/products/smart-streetlight](https://solartodo.com/products/smart-streetlight) · Engineering guide: [smart streetlight engineering guide](https://solartodo.com/guides/smart-streetlight-engineering-guide)
- Engineering product line: [mall.solartodo.com/c/line/engineering](https://mall.solartodo.com/c/line/engineering)
