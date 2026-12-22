# 6. The river line comes from OpenStreetMap

**Decision.** The channel is the mapped river near the GloFAS cell, widened with the water mask of the
elevation model. Flow accumulation is only the fallback.

**Why.** In flat valleys the elevation model cannot tell the river from its old meanders and canals, so
flow accumulation may follow the wrong one. Large rivers are mapped almost everywhere, because they were
among the first things people drew.

**Detail.** One river is often split into pieces with different names. Pieces that share any name or a
Wikidata id are joined.
