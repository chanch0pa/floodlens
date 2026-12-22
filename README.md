# FloodLens

FloodLens shows what a river flood would do to a place. You choose an area on a map, and it tells you where the water would stand, how many people live there, and which roads, schools and hospitals it would reach.

It works for any area on Earth with a large enough river. All the data is open.

> This is a first estimate and not an official warning. In an emergency, follow your local authorities.

![Water rises in a 3D model of the Ishim valley](docs/screens/hero.gif)

## Status

The project is being uploaded in seven parts, so some of the code is still missing here. Instructions for running it will come with the last part.

## Why it is useful

Global models already forecast how much water a river will carry. The answer looks like "1,786 m³/s". That number does not tell a mayor which roads to close.

FloodLens takes the same number and turns it into places on a map. For the flood of April 2024 in Petropavl, Kazakhstan, it means about 15,000 people living in the flooded area, 4,500 buildings in the water and 102 km of closed roads.

## What it does

- finds the main river in the area and reads its forecast for the next 30 days
- tells how rare such a flood is and how likely it is now
- draws the flooded land and the depth of the water
- counts people, buildings, schools, hospitals and closed roads
- finds places that can no longer reach a hospital by a dry road
- writes a short warning in English, Russian and Kazakh, with the reasons to trust it or doubt it
- replays past floods and compares them with satellite pictures

![The results for Petropavl](docs/screens/run.png)

## How it works

1. The river forecast comes from GloFAS, a global flood model.
2. FloodLens compares it with every year since 1997 to see how unusual the flow is.
3. A height map from the Copernicus satellites shows how high each piece of land is above the river.
4. The shape of the valley turns the river flow into a water level.
5. Land that is lower than this level and connected to the river is marked as flooded.
6. OpenStreetMap and WorldPop show who and what is there.

The formulas are in [docs/methodology.md](docs/methodology.md).

## How accurate it is

The model was checked on two real floods and was not adjusted to either of them.

| | Petropavl, 2024 | Lokoja, Nigeria, 2022 |
|---|---|---|
| Part of the real flood it found | 69% | 68% |
| Part of its flood that was dry in reality | 2% | 1% |

When FloodLens shows water, there was usually water. But it misses about a third of the flood, so the real one can be larger.

![Comparison with the satellite picture of Petropavl](docs/screens/check.png)

It does not know about dams, ice jams or most flood walls, and heights in the terrain data can be wrong by up to 4 m. The full list is in [docs/limitations.md](docs/limitations.md).

## Data

River flow: GloFAS v4 through [Open-Meteo](https://open-meteo.com/). Terrain: Copernicus DEM. Map: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors. Population: [WorldPop](https://hub.worldpop.org/). Satellite pictures contain modified Copernicus Sentinel data.

The code has an [MIT licence](LICENSE). The data have [their own licences](DATA_LICENSES.md).
