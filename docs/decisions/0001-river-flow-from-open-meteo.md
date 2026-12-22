# 1. River flow from GloFAS through Open-Meteo

**Decision.** Forecast and history come from the Open-Meteo Flood API, which serves GloFAS v4.

**Why.** It needs no key, answers in a second, gives all 50 ensemble members, and has one format for the
past and the future. The Copernicus data store has the same data, but needs an account, a queue and
gigabytes of GRIB files, so nobody could try FloodLens in five minutes.

**Price.** The free service is for non-commercial use. The history starts in 1997, not in 1984 as the
API suggests, so there are 28 full years for the statistics.

**Other options.** Copernicus EWDS directly (kept in mind for a commercial installation, the provider is
one class), Google Flood Hub (no open archive for every river).
