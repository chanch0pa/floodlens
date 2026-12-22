# Decisions

Short records of choices that are not obvious from the code: what was chosen, why, and what else was
possible. Newer records may replace older ones and then say so.

| No. | Decision |
|---|---|
| [1](0001-river-flow-from-open-meteo.md) | River flow from GloFAS through Open-Meteo |
| [2](0002-gev-with-gumbel-fallback.md) | GEV for rare floods, Gumbel when the fit is not credible |
| [3](0003-hand-instead-of-hydrodynamics.md) | HAND and a rating curve instead of a hydrodynamic model |
| [4](0004-hand-to-the-main-river.md) | Height is measured to the main river only |
| [5](0005-bathymetry-correction.md) | The hidden river bed is added back to the rating curve |
| [6](0006-river-line-from-openstreetmap.md) | The river line comes from OpenStreetMap |
| [7](0007-second-case-lokoja.md) | Lokoja on the Niger as the second case |
| [8](0008-observed-flood-from-sentinel-2.md) | Our own flood outline for Petropavl |
| [9](0009-population-files-whole.md) | WorldPop country files are downloaded whole |
| [10](0010-own-overpass-client.md) | Our own Overpass client, OSMnx only builds the graph |
| [11](0011-two-ways-to-run.md) | The same code runs with Docker and without it |
| [12](0012-cap-is-always-a-draft.md) | CAP files are always drafts |
| [13](0013-alerts-name-the-mildest-scenario.md) | An alert describes the mildest scenario that crosses the threshold |
| [14](0014-one-layer-per-half-metre.md) | Rising water is a stack of map layers |
| [15](0015-design-language.md) | Design: the staff gauge, one accent, few glows |
| [16](0016-gsap-lenis-motion.md) | Motion for the app, GSAP and Lenis for the story pages |
| [17](0017-map-after-the-figures.md) | The map starts after the figures |
| [18](0018-recorded-answers-in-tests.md) | Tests use recorded answers of the real services |
