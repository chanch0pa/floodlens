# Settings

## The server

Copy `.env.example` to `.env` and change what you need. Without changes, everything runs on http://localhost:8080.

| Name | What it does |
|---|---|
| `POSTGRES_PASSWORD` | Password of the database. Change it if other people can reach the server |
| `WEB_PORT` | Port of the website |
| `FLOODLENS_PUBLIC_URL` | Address that is written into alert messages |
| `FLOODLENS_USER_AGENT` | How FloodLens introduces itself to the data services. Add a contact if you host it publicly |
| `FLOODLENS_TELEGRAM_BOT_TOKEN` | Optional. Token of a bot from @BotFather, for messages in Telegram |
| `FLOODLENS_ALLOW_PRIVATE_WEBHOOKS` | `true` allows webhooks to addresses inside your own network. They are refused by default |

## The model

The numbers that shape a result are in [`defaults.yaml`](../backend/floodlens/config/defaults.yaml). To change some of them, write a YAML file with the same structure and set `FLOODLENS_CONFIG` to its path. You only need the lines that differ.

| Setting | What it does |
|---|---|
| `aoi.max_area_km2` | Largest area that can be calculated |
| `river.search_year_offset` | Which year is used to find the largest river. 1 means the last full year |
| `river.near_peak_ratio` | Cells with at least this share of the largest flow count as the same river |
| `river.min_mean_discharge` | Rivers with less flow than this, in m³/s, are refused |
| `river.snap_km` | How far the mapped river may be from the GloFAS cell |
| `climatology.start_year` | First year to ask for. The archive has values from 1997 |
| `climatology.max_abs_shape` | If the curve of rare floods is steeper than this, a simpler one is used |
| `scenarios.design_return_periods` | What-if floods that are added to every run |
| `terrain.burn_depth_m` | How deep the river is cut into the terrain to find flow directions. It does not change the water depth |
| `terrain.reference` | `main_stem` or `all_channels`, see [decision 4](decisions/0004-hand-to-the-main-river.md) |
| `rating.manning_n` | Roughness of the river bed. Tuning to a past flood replaces it |
| `rating.bathymetry_correction` | Adds the hidden river bed, see [decision 5](decisions/0005-bathymetry-correction.md) |
| `inundation.band_step_m` | Step of the water animation on the map |
| `exposure.building_occupancy` | People per building. Used only when WorldPop does not answer |
| `exposure.population_max_download_mb` | Population files larger than this are not downloaded |
| `access.blocked_depth_m` | A road is closed when the water on it is deeper than this |
| `confidence.dem_vertical_error_m` | Possible error of the terrain heights, as published for Copernicus GLO-30 |
