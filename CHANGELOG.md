# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [2.4.0] — 2026-12-21

### Added
- **Interface languages**: a Language selector switches the web app between English (default), Spanish, French,
  Arabic (right-to-left layout), Portuguese, Russian, Korean and Japanese. Tabs, inputs, notes, results, product
  and guide headings and the preliminary label are shown in the chosen language; the calculation engine, the
  CSV / JSON export and the shareable-link format stay language-neutral, so exported files and links are the same
  in every language. The language can also be set with `?lang=es` (or fr, ar, pt, ru, ko, ja) in the page URL and
  is remembered in the browser. File `docs/i18n.js`.
- Tests: `tests/js/test_ui_i18n.js`.

## [2.3.0] — 2026-12-11

### Added
- **Night hours by latitude and month**: dusk-to-dawn operating hours per night for each month (sunset, civil or nautical
  twilight switching), annual mean, longest / shortest month and a suggested value for the dimming estimate. Web tab with a
  one-click "Use in Dimming energy tab" button, Python `night_hours`, CLI `nighthours`, JavaScript `SLC.night_hours`;
  result cards link SOLARTODO lighting pages and guides. Lighting only; no PV or battery sizing.
- Tests: `tests/test_nighthours.py`, `tests/js/test_nighthours.js`, `tests/js/test_ui_nighthours.js`.

## [2.2.0] — 2026-12-10

### Added
- **Uniformity quick check** from a rectangular grid of illuminance values (lux): E_avg, E_min, E_max,
  Uo = E_min / E_avg, E_min / E_max, per-row ratios and the lowest point; optional PASS / FAIL against an
  indicative C or P class or your own E_avg, E_min and Uo targets. Web tab, Python `uniformity_check` /
  `parse_grid`, CLI `uniformity`, JavaScript `SLC.uniformity_check`; result cards link SOLARTODO lighting pages and guides.
- Share links now also store text areas (the grid).
- Tests: `tests/test_uniformity.py`, `tests/js/test_uniformity.js`, `tests/js/test_ui_uniformity.js`.

## [2.1.1] — 2026-12-09 — clean baseline

This release starts a fresh, single-commit history for the repository. Earlier
versions are summarised below; their individual commits and releases were retired.

### Changed
- Single-source version: `VERSION` is the only place to edit; `tools/sync_version.py`
  writes it into the package, page footer, JSON-LD, README, Hugging Face card and tests,
  and `--check` fails when any of them disagree. Page, README, release tag and Hugging
  Face title now all show 2.1.1.
- JSON-LD publisher is `SOLARTODO LIMITED` with `@id` `https://solartodo.com/#organization`.

### Removed
- Repository-side brand-check script and CI template (checks now run before publishing,
  outside the repository).

## Earlier versions (summary)

- **2.1.0** (2026-12-09): dimming-profile energy estimate for the luminaires only (web tab, Python, CLI, JS;
  presets, custom blocks, motion sensing; annual kWh and % saving; no PV or battery sizing, no prices).
- **2.0.0** (2026-12-09): SOLARTODO-only sources; SOLARTODO engineering guides and example
  product pages under each result; JSON Schema for product categories.
- **1.6.x** (2026-12-07/09): courtyard and pathway spacing mode (web, Python, CLI, JS).
- **1.5.0** (2026-12-06): SVG pole-layout plan view.
- **1.4.0** (2026-12-05): road-type presets (residential, arterial, highway, car park, pathway).
- **1.3.0** (2026-12-04): CSV / JSON result export.
- **1.2.0** (2026-12-03): metric/imperial unit switch; preliminary-selection label.
- **1.1.0** (2026-12-03): matching SOLARTODO product category links, shareable links, output schema.
- **1.0.0**: lighting class, average illuminance (lumen method), pole spacing, high-mast layout.
