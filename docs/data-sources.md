# Data sources

Every endpoint below was called before it was used. The date is the day of the last check. All downloads
are cached with a time limit, and every run lists its sources, their dates and SHA-256 hashes in
`manifest.json`.

FloodLens identifies itself as `FloodLens/<version>` in the `User-Agent`. It sends no personal data.

## River flow: GloFAS v4 through Open-Meteo

| | |
|---|---|
| Endpoint | `GET https://flood-api.open-meteo.com/v1/flood` |
| Checked | 2026-12-22 |
| Parameters used | `latitude`, `longitude` (lists are allowed), `daily=river_discharge`, `start_date`, `end_date`, `forecast_days`, `past_days`, `ensemble=true`, `models=consolidated_v4` |
| Answer | Daily series. With `ensemble=true` also `river_discharge_member01` to `member50` |
| Licence | CC BY 4.0. The free service is for non-commercial use, see the [terms](https://open-meteo.com/en/terms) |

What differs from the documentation or surprised us:

- `start_date` accepts 1984, but the values are empty before 1997-01-01 in every cell we tried. The
  record is therefore 1997 to the last full year.
- `consolidated_v4` ends some months before today. Forecasts use the default model.
- Too many calls in a minute give `429` with the text "Minutely API request limit exceeded". FloodLens
  asks for up to 50 cells at once and waits before it tries again.

## Terrain: Copernicus DEM GLO-30

| | |
|---|---|
| Endpoint | `https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N54_00_E069_00_DEM/…_DEM.tif` |
| Checked | 2026-12-22 |
| Also used | `AUXFILES/…_WBM.tif` in the same folder, the water mask |
| Access | Public bucket, cloud optimised GeoTIFF. Only the needed windows are read |
| Licence | Free with attribution: "© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" |

## Buildings, services, roads, rivers: OpenStreetMap through Overpass

| | |
|---|---|
| Endpoints | `overpass-api.de`, `overpass.openstreetmap.fr`, `overpass.kumi.systems`, `overpass.private.coffee`, tried in this order |
| Checked | 2026-12-22. The first was often busy, the second answered, the last two returned errors that day |
| Rules | One request at a time, 90 s time limit, growing pauses, answers cached for 14 days |
| Licence | [ODbL 1.0](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors |

## People: WorldPop

| | |
|---|---|
| Endpoint | `GET https://hub.worldpop.org/rest/data/pop/G2_CN_POP_R25A_100m?iso3=KAZ`, then the file from the answer |
| Checked | 2026-12-22 |
| Data | Constrained estimates for 2025, cells of 100 m, DOI [10.5258/SOTON/WP00839](https://doi.org/10.5258/SOTON/WP00839) |
| Licence | CC BY 4.0 |

The server refuses byte ranges, so a country file is downloaded once and kept. Kazakhstan is 50 MB,
Nigeria 157 MB. Files over 900 MB are skipped, and people are then estimated from buildings.

## Place search: Open-Meteo Geocoding

`GET https://geocoding-api.open-meteo.com/v1/search?name=…&count=6&language=ru`, checked 2026-12-22,
CC BY 4.0, based on GeoNames. It does not know Kazakh, so names are asked for in Russian there.

## Observed floods

| Case | Source |
|---|---|
| Petropavl 2024 | Own outline from Copernicus Sentinel-2 L2A, 21 April 2024, no clouds. Water is `MNDWI > 0` with a check in the infrared, see `backend/floodlens/validation/sentinel2.py`. Scenes come from `https://earth-search.aws.element84.com/v1` |
| Lokoja 2022 | [UNOSAT FL20221019NGA](https://data.humdata.org/dataset/satellite-detected-water-extents-between-1-and-25-october-2022-over-nigeria), VIIRS, 375 m, CC BY-SA 4.0 |

We looked for a Copernicus EMS, UNOSAT or HDX outline of the Petropavl flood on 2026-12-22 and found
none. If you know one, run it through the same check:

```bash
floodlens validate --run examples/petropavl-2024 --observed your-flood.geojson
```

## Map

| What | Source | Licence |
|---|---|---|
| Vector tiles | [OpenFreeMap](https://openfreemap.org), `https://tiles.openfreemap.org/styles/dark` and `positron` | © OpenMapTiles, data © OpenStreetMap contributors |
| Relief | [Mapterhorn](https://mapterhorn.com), `https://tiles.mapterhorn.com/tilejson.json`, Terrarium encoding | © Mapterhorn, sources on its attribution page |

Both need no key. Other servers can be set with `VITE_BASEMAP_DARK`, `VITE_BASEMAP_LIGHT` and
`VITE_TERRAIN_TILEJSON`.

## Country borders

`backend/floodlens/data/countries.geojson` is Natural Earth 1:50m, public domain. It only tells which
WorldPop file to load.
