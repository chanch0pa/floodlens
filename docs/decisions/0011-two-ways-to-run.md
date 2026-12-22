# 11. The same code runs with Docker and without it

**Decision.** Docker Compose starts PostGIS, Redis, API, worker and web. `floodlens serve` runs the same
API with SQLite and a queue inside the process.

**Why.** Compose is right for a server. For a first look or for development, five containers are a lot,
and some people cannot install Docker. Geometry is stored through one column type that writes PostGIS
geometry or GeoJSON text, everything else is the same.

**Limit.** Without Docker runs are lost when the process stops. They are then marked as failed, with a
hint to start them again.
