# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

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
