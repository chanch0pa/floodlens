# 8. Our own flood outline for Petropavl

**Decision.** The observed flood of April 2024 is derived from Sentinel-2 with the water index MNDWI.

**Why.** No open outline of this flood was found at Copernicus EMS, UNOSAT or HDX (22 December 2026).
There is a cloudless scene from 21 April 2024, one day after the calculated peak.

**Price.** It is our own product. It also shows lakes and melt water that did not come from the river,
so it makes the model look worse. The code is in the repository and can be repeated with
`floodlens observe`.
