# 10. Our own Overpass client, OSMnx only builds the graph

**Decision.** All OpenStreetMap downloads go through one small client. OSMnx turns the downloaded roads
into a graph.

**Why.** The public servers are often busy. OSMnx knows one address and may sleep for minutes. Our client
asks four servers in turn, waits only 30 s in the first round, remembers which one answered, keeps the
answers for 14 days, and explains a failure in one sentence.

**Manners.** One request at a time, growing pauses, an honest `User-Agent`.
