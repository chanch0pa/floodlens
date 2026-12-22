# 5. The hidden river bed is added back to the rating curve

**Decision.** The cross-section of the rating curve gets a constant part, chosen so that level zero
carries the median flow of the river.

**Why.** Radar sees the surface of the water. The bed below it is missing in the elevation model, so the
plain curve says that a river at its usual level carries nothing. A small forecast would then already
raise the water by metres.

**How.** Manning's formula is solved for the area that carries the median flow with the wetted perimeter
at level zero.

**Consequence.** All levels are metres above the usual level, which is also easier to explain.
