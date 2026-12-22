# 4. Height is measured to the main river only

**Decision.** Only the main river counts as drainage when HAND is computed
(`terrain.reference: main_stem`). `all_channels` can be set in the configuration.

**Why.** The usual HAND measures the height above the *nearest* stream. Then every ditch gets the level
of the big river, and a flood on the Ishim would fill small valleys on the plateau, 40 m above it. The
forecast is for one river, so the height has to be measured to that river.

**Price.** Water that backs up into tributaries is only followed as far as the terrain falls to the main
river.
