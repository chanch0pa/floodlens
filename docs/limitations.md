# Intended use and limits

**FloodLens is a screening tool. It is not an official warning and does not replace hydrologists,
river gauges or local authorities.**

## What it is for

- A first look at an area without its own flood model: which places deserve attention, which roads to
  check, whom to call.
- Understanding a past flood, and training.
- A starting point for a study, before better local data are found.

## What it must not be used for

- Deciding alone whether to evacuate, open or close a dam, or build.
- Insurance, land prices or anything about a single house.
- Issuing warnings to the public without a person who checks them. Every CAP file says `Draft`.

## What the model leaves out

| Limit | What it means |
|---|---|
| GloFAS is itself a model, with cells of about 5 km | No ice jams, dam releases or small streams. Flow can be biased for a whole river. |
| No levees, few flood walls | A protected district may look flooded. |
| Terrain error of up to 4 m (LE90 of GLO-30) | Trees and buildings are part of the height. In flat valleys the edge of the water moves by hundreds of metres. |
| One level for the whole reach | The flood wave is not followed downstream. Every depth is for the peak. |
| 28 years of river data | A flood once in 100 years is extrapolated. The range is stored in `hydrology.json`. |
| OpenStreetMap is incomplete | Missing buildings are missing in the counts. The confidence note compares mapped buildings with people. |
| WorldPop is an estimate of residents | It does not know who is at work, at school or already gone. |
| Bridges are open, all other roads close at 30 cm | Damaged bridges and traffic are not modelled. |
| Roads end 5 km outside the area | A hospital further away is not counted. |
| Only the largest river of the area | Floods from smaller rivers and from rain in the city are missing. |

## What the two checks show

| | Petropavl 2024 | Lokoja 2022 |
|---|---|---|
| Hit rate | 0.69 | 0.68 |
| False alarm ratio | 0.02 | 0.01 |
| CSI | 0.68 | 0.67 |
| CSI without permanent water | 0.72 | 0.60 |
| CSI after tuning | 0.74 | 0.70 |

- **The model floods too little.** Satellites saw 156 km² of water around Petropavl, the model gives
  109 km². It rarely floods dry land, but it misses about a third of the water.
- Tuning ends at a roughness of 0.17 in both cases, far above the usual 0.03 to 0.10 for rivers. That
  is a sign that something else is compensated: too little flow in GloFAS, or water held back by
  embankments. The tuned value is a correction, not a property of the river bed.
- GloFAS puts April 2024 at Petropavl on a level with 1997 and 2005. The return period of 28 years is
  therefore uncertain.
- The satellite outlines have their own errors. Sentinel-2 also sees lakes and melt water that never
  touched the river, and misses water under trees. The UNOSAT outline for Lokoja has cells of 375 m.
- Two rivers say little about a third one. Before relying on FloodLens for a place, check it with a
  flood that is known there.

## Past floods are not old forecasts

A replay uses flow that was calculated after the event with observed weather. A real forecast from that
time would have been less certain. Replays show what the flood part of the model can do, and nothing
about how early a warning would have come.
