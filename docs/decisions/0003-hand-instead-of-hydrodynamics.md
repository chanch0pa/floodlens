# 3. HAND and a rating curve instead of a hydrodynamic model

**Decision.** Water depth is the water level minus the height above the river (HAND). The level comes
from a synthetic rating curve.

**Why.** It needs nothing but an elevation model, works for any river on Earth, and takes seconds. A
hydrodynamic model needs a surveyed river bed, boundary conditions and hours, and with a global
elevation model its extra physics would rest on the same poor heights.

**Price.** No flood wave, no flow over levees, one level for the whole reach. This is written in the
[limits](../limitations.md) and on the page "Method and limits".

**Other options.** LISFLOOD-FP or HEC-RAS 2D for a single city with good data, ready-made global hazard
maps (they show fixed return periods and cannot follow a forecast).
