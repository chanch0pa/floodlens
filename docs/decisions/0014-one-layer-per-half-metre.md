# 14. Rising water is a stack of map layers

**Decision.** For every half metre of level there is one zone of newly flooded land and one map layer.
Animation only changes the colour and opacity of the layers.

**Why.** New polygons for every frame would have to be cut into tiles again each time. With fixed shapes
the graphics card does the work, and the level can move freely up and down.

**Price.** One more file per run, about 1.5 MB for a large flood.
