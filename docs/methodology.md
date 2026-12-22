# How a run works

This is the full description. The page "Method and limits" in the app says the same in fewer words.
Every number below is a setting, see [settings](settings.md).

A run takes an area, a mode (forecast or past flood) and, if wanted, a point on the river. It goes
through eleven steps, and each of them is stored with its state, so the app can show progress and say
exactly where something failed.

## 1. River

GloFAS is a grid with cells of about 5 km. FloodLens asks for the last full year of daily flow in
every cell inside the area and takes the cell with the largest average flow. Cells within 10% of the
best one are treated as the same river, and the one closest to the middle of the area wins. The person
can move the point by hand.

The line of the river comes from OpenStreetMap: the longest named river that passes within 7 km of the
cell. Segments count as one river when they share a name in any language or a Wikidata id. Where
nothing is mapped, the line follows the largest flow accumulation in the elevation model.

## 2. How rare is a flow

The highest daily flow of every full year (1997 to 2024 at the moment) goes into a generalised extreme
value distribution, fitted by maximum likelihood. If its tail is not credible (shape parameter outside
±0.5), a Gumbel distribution is used. The fit gives the flow for return periods of 2, 5, 10, 20, 50 and
100 years. Three hundred bootstrap repeats give an 80% range for each of them.

"Once in 20 years" means a 5% chance in any year. It does not mean that the next one is 20 years away.

## 3. Forecast or past flood

**Forecast.** GloFAS gives 50 ensemble members for the next 30 days. The chance of a flood is the share
of members that reach its flow, per day and for the whole period. Three scenarios follow the median,
the 75th percentile and the highest member.

**Past flood.** The flow comes from the GloFAS reanalysis, which was calculated after the event with
observed weather. It acts as a perfect forecast. **It is not the forecast that was issued at the time**,
and the app says so next to every such result.

Two what-if floods, once in 10 and once in 100 years, are always added.

## 4. Terrain

Copernicus DEM GLO-30 is read in small windows from the public bucket, moved to the local UTM zone at
30 m and cut to the area plus 5 km. Its water mask shows how wide the river is.

## 5. Height above the river

The river is lowered by 12 m for routing only, pits and flats are filled, and every cell gets a D8 flow
direction (`pysheds`). Following these directions, each cell finds the place where its water would
enter the river. The difference in height is HAND, height above nearest drainage. Only the main river
counts as drainage, see [ADR 4](decisions/0004-hand-to-the-main-river.md).

The water surface of the river is smoothed along its length. A mapped line often runs one or two cells
beside the river in the elevation model and would pick up the height of the bank.

## 6. From flow to level

For every level `h` from 0 to 15 m in steps of 0.1 m, the reach gives a flooded volume `V` and a wetted
bed area `B` (corrected for slope). With reach length `L`:

```text
A = V / L          cross-section
P = B / L          wetted perimeter
R = A / P          hydraulic radius
Q = 1/n · A · R^(2/3) · S^(1/2)     Manning
```

`S` is the slope of the water surface, `n` is roughness, 0.06 until it is calibrated. This is the
HAND-SRC approach of Zheng et al. (2018), also used by the NOAA Office of Water Prediction.

An elevation model shows the surface of a river and not its bed, so the plain curve says that no water
flows at level zero. FloodLens adds the missing cross-section, so that level zero carries the median
flow of the river ([ADR 5](decisions/0005-bathymetry-correction.md)). All levels are therefore metres
**above the usual level**.

Read backwards, the curve turns a flow into a level. If the flow is beyond 15 m, the run says that the
real water may be higher.

## 7. Flooded land

Depth is `h − HAND` where it is positive. Cells that are not connected to the river through other wet
cells are dropped, and so are patches of fewer than 6 cells. The result is turned into polygons for
three classes: up to 0.5 m, 0.5 to 1.5 m, over 1.5 m. A second set with one zone per half metre of level
drives the animation of rising water on the map.

## 8. What the water reaches

- **Buildings and services** come from OpenStreetMap. The depth of a building is the deepest water
  inside its outline, for a point within 10 m. It counts as affected from 10 cm.
- **People** come from WorldPop, 100 m cells for 2025. If WorldPop does not answer, people are estimated
  as 3.2 per mapped building, and the result says which way was used.

## 9. The way to a hospital

A road is closed where water is deeper than 30 cm. Bridges stay open. For every H3 hexagon (resolution
8, about 0.7 km²) the fastest way to a hospital that stays dry is measured before and after the flood,
with one search that starts at all hospitals at once. A hexagon is *cut off*, *slower* (more than twice
as long), or *unchanged*. Places that had no hospital in reach before are counted apart.

## 10. Confidence

A fixed set of rules, no machine learning. Every rule gives 0, 1 or 2 points and a sentence that the
reader sees.

| Rule | Full points when |
|---|---|
| Agreement of the forecast | at least 70% of the members reach this flow |
| Days to the peak | 10 or fewer |
| Length and spread of the river record | the 80% range is within 35% of the value |
| Terrain error against water level | the level is at least twice the error of 4 m |
| Completeness of the map | at least 120 mapped buildings per 1,000 people |
| Calibration | the model was tuned to an observed flood here |

The points are scaled to ten: 7 is high, 4 is medium. Without calibration a result is never rated high.

## 11. Warning

Templates in English, Russian and Kazakh turn the result into text. No language model takes part.
The same content is exported as CAP 1.2, always with status `Draft`
([ADR 12](decisions/0012-cap-is-always-a-draft.md)), and as a page for printing.

## Checking and tuning

An uploaded flood outline is drawn on the grid of the model and compared cell by cell:

```text
hit rate            hits / (hits + misses)
false alarm ratio   false alarms / (hits + false alarms)
CSI                 hits / (hits + misses + false alarms)
```

A second set of scores leaves out permanent water, because a river that is always there is easy to get
right. Tuning tries a range of roughness values and keeps the one with the best CSI. One flood cannot
tell roughness and a wrong flow apart, because both only move the level. So the flow is left alone,
unless the best roughness sits at the very edge of its range. The value is stored for the area, and the
next run uses it.

## Sources

- Zheng, X. et al. (2018). GeoFlood: Large-scale flood inundation mapping based on high-resolution
  terrain analysis. *Water Resources Research* 54. And: River channel geometry and rating curve
  estimation using height above the nearest drainage, *JAWRA* 54(4).
- Nobre, A. D. et al. (2011). Height Above the Nearest Drainage, a hydrologically relevant new terrain
  model. *Journal of Hydrology* 404.
- Harrigan, S. et al. (2020). GloFAS-ERA5 operational global river discharge reanalysis. *Earth System
  Science Data* 12.
