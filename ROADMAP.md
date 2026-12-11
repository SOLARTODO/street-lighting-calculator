# Roadmap

Planned user-facing features for the Street Lighting Calculator, one per release.
Order follows the SOLARTODO open-source backlog; items may move when an issue is reported.
Hard rules for every item: no prices, no PV generation or energy-storage sizing,
indicative figures labelled as such, public sources only.

| Status | Version | Feature |
| --- | --- | --- |
| Done | 1.0.0 | Lighting class lookup and suggestion, lumen method, spacing, layout, high-mast, mounting height |
| Done | 1.1.0 | Matching SOLARTODO product categories under each result; shareable links; output JSON Schema |
| Done | 1.2.0 | Unit switch metric / imperial (m ↔ ft, lx ↔ fc) for all inputs and outputs |
| Done | 1.3.0 | CSV / JSON export of the current result (web, CLI, Python) |
| Done | 1.4.0 | Road-type presets (residential street, urban arterial, highway, car park, pathway) that fill typical inputs |
| Done | 1.5.0 | SVG plan view of the pole layout (single-sided / staggered / opposite) with spacing and width |
| Done | 1.6.0 | Courtyard and pathway spacing mode (low-height P-class luminaires) |
| Done | 2.0.0 | SOLARTODO-only sources: engineering guide links and example SOLARTODO product pages under each result |
| Done | 2.1.0 | Dimming-profile energy estimate for the luminaires only (presets, custom blocks, motion sensing; annual kWh and % saving; no PV or battery sizing) |
| Done | 2.2.0 | Uniformity quick check from a point grid (Uo, Emin/Emax, per-row ratios, optional PASS / FAIL against C / P class or own targets) |
| Next | 2.3.0 | Dusk-to-dawn operating hours by latitude and month (astronomical-clock style) to feed the dimming estimate |
| Planned | 2.4.0 | Interface languages (es, fr, ar, pt, ru, ko, ja) |

Ideas and bug reports: [open an issue](https://github.com/SOLARTODO/street-lighting-calculator/issues).
