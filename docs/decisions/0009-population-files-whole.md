# 9. WorldPop country files are downloaded whole

**Decision.** The population file of a country is downloaded once and kept.

**Why.** Reading only the needed window would be nicer, but the server refuses byte ranges. Kazakhstan is
50 MB and took two minutes, every later run there takes a fraction of a second.

**Limit.** Files over 900 MB are not downloaded. People are then estimated from mapped buildings, and
the result says so.
