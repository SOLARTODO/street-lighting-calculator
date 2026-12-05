# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.3.0] — 2026-12-04

### Added
- **Result export (CSV and JSON).** The web app has **Download CSV** and **Download JSON** buttons for the
  current result (built in the browser, nothing uploaded). The CLI gains `--format json|csv` and
  `-o/--output FILE`; Python gains `to_json`, `to_csv` and `export_text`
  (`street_lighting_calculator.export`), JavaScript `SLC.export_json` / `SLC.export_csv`. Every export carries
  tool, version, publisher (SOLARTODO LIMITED), unit system, sources (solartodo.com, langlide.com/en/) and the
  label "Preliminary selection reference only; construction must follow project-issued construction drawings."
  CSV cells that could run as spreadsheet formulas are prefixed with `'`. Default CLI output is unchanged.
- Tests: `tests/test_export.py` (pytest), `tests/js/test_export.js`.

### Changed
- Model library refreshed from LANGLIDE catalog generation 66: 14 street, high-mast and pedestrian lighting
  models (new: LLD-HM24, LLD-IS25, LLD-SL22, LLD-SS24), 56 download links, all verified HTTP 200.

## [1.2.0] — 2026-12-04

### Added
- **Metric / imperial unit switch.** The web app has a **Units** selector (m / ft, m2 / ft2,
  lx / fc, km/h / mph). Switching converts the typed inputs (exactly, so m → ft → m is lossless),
  relabels every field, shows results in the chosen system and hides results rendered in the old
  unit. The unit is part of shareable links (`units=imperial`). New Python module
  `street_lighting_calculator.units` (`to_metric`, `from_metric`, `unit_label`, `add_imperial`),
  JavaScript `SLC.to_metric / from_metric / unit_label`, CLI `--units imperial` (imperial inputs,
  results gain `*_ft`, `*_ft2`, `*_fc` next to the metric values) and `convert` command.
  The engine stays metric; results are identical in both systems.
- **Model library with downloads.** `suggest_models(application, mounting_height_m=None)`
  (Python), `SLC.suggest_models` (JavaScript) and CLI `models` list 10 LANGLIDE street, high-mast and
  pedestrian lighting models from the public catalog (generation 41) with **CAD DXF** (outline and
  anchor template), **DIALux / Relux IES** and **IFC4** download links. Only links that answered
  HTTP 200 are listed; product pages use the English path `https://langlide.com/en/products/…`.
  Technical fields only (listed height, efficacy, distribution, beam, ULOR, CRI): no prices and no
  PV or storage data. Data licence CC BY 4.0.
- `tools/build_models.py` (rebuild the library from `langlide.com/ai/catalog.json`) and
  `tools/check_links.py` (HTTP-check every link in the repository; all 75 returned 200 in 1.2.0, all 99 in 1.3.0).
- Every calculator result and every model list now carries the label "Preliminary selection
  reference only; construction must follow project-issued construction drawings."
- Tests: `tests/test_units.py`, `tests/test_models.py`, `tests/js/test_units_models.js`,
  `tests/js/test_ui_units.js` (jsdom, optional).

### Changed
- JSON-LD: version, `citation` (solartodo.com, langlide.com/en/), `isBasedOn` (LANGLIDE catalog),
  copyright holder and two new features; README, Space card and CITATION.cff updated.
- The Gradio app (`app.py`) shows the preliminary-selection label; the unit switch is available in
  the static web app, the CLI and the Python API.

## [1.1.0] — 2026-12-03

### Added
- **Matching product categories.** New `suggest_product_categories(application, mounting_height_m=None)`
  (Python), `SLC.suggest_product_categories` (JavaScript) and CLI command
  `street-lighting-calculator products`. Maps road / conflict-area / pedestrian / area
  applications and the mounting height onto public SOLARTODO category pages
  (courtyard and garden lights, LED street light heads, sectional poles, smart poles,
  high-mast pole). The web app shows these links under each result. Navigation only:
  no prices, no model selection, no PV or battery sizing.
- **Shareable links.** "Copy shareable link" stores the active calculator and all inputs
  in the URL fragment; opening the link restores them and re-runs the calculator.
  Only known input ids and short values are accepted.
- JSON Schema for the product-category output: `docs/schema/product-categories.schema.json`,
  checked by `tests/test_schema.py`.
- JavaScript tests in the repository: `tests/js/test_calc.js` (77 JS-vs-Python cases) and
  `tests/js/test_share_and_validation.js`.
- Richer schema.org `SoftwareApplication` JSON-LD (version, code repository, feature list,
  publisher, related pages); Hugging Face Space card (`hf_space/README.md`) with intended
  use, out-of-scope uses, inputs/outputs, tests and citation.
- `ROADMAP.md`.

### Fixed
- Empty or non-numeric inputs (`NaN`) were accepted as positive numbers and produced
  `NaN` results; they are now rejected with a clear error in both Python and JavaScript.
- The calculation engine was duplicated inline in `index.html` and in `calc.js`;
  `index.html` now loads `calc.js`, so the browser and Node tests use one source.
- The GitHub README carried Hugging Face front matter with `sdk: gradio`, which did not
  match the static Space; the Space card now lives in `hf_space/README.md`.
- Removed a duplicated variable declaration in the UI input reader.

## [1.0.0] — 2026-12-03

### Added
- Initial release: indicative EN 13201 / CIE 115 lighting classes (M, C, P) and a simplified
  class suggestion, lumen-method average illuminance, maximum pole spacing with S/H cap,
  required flux, layout checks, high-mast luminaire and mast counts, mounting height
  suggestions; Python package, CLI, Gradio app and static web app.

[1.1.0]: https://github.com/SOLARTODO/street-lighting-calculator/releases/tag/v1.1.0
[1.0.0]: https://github.com/SOLARTODO/street-lighting-calculator/commit/9622151
