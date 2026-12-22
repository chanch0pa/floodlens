from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import httpx
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.errors import RasterioIOError
from rasterio.warp import reproject

from floodlens.config import ModelConfig
from floodlens.core.cache import FileCache
from floodlens.core.errors import FloodLensError, SourceUnavailable
from floodlens.core.geo import Aoi, RasterGrid, countries_of
from floodlens.core.http import Http
from floodlens.providers.copdem import pixel_window

log = logging.getLogger(__name__)


@dataclass
class Population:
    people: np.ndarray
    method: str
    detail: str


class PopulationProvider(Protocol):
    def fetch(self, aoi: Aoi, grid: RasterGrid) -> Population: ...


class WorldPop:
    def __init__(self, http: Http, cache: FileCache, cfg: ModelConfig):
        self.http, self.cache, self.cfg = http, cache, cfg

    def _file(self, iso3: str) -> tuple[str, str]:
        url = f"{self.cfg.sources.worldpop_url}/{self.cfg.exposure.population_dataset}"
        ttl = self.cfg.cache_ttl_hours["osm"]
        rows = self.http.json("WorldPop", url, {"iso3": iso3}, ttl_hours=ttl).get("data") or []
        year = str(self.cfg.exposure.population_year)
        row = next((r for r in rows if str(r["popyear"]) == year), rows[-1] if rows else None)
        files = [f for f in (row or {}).get("files", []) if f.endswith(".tif")]
        if not row or not files:
            raise SourceUnavailable(f"WorldPop has no population grid for {iso3}")
        return files[0], str(row["popyear"])

    def _country_grid(self, url: str) -> Path:
        path = self.cache.path("worldpop-countries", {"url": url}, ".tif")
        if path.exists():
            return path
        limit = self.cfg.exposure.population_max_download_mb * 1024 * 1024
        tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.tmp")
        try:
            with self.http.client.stream("GET", url, timeout=120) as response:
                response.raise_for_status()
                if int(response.headers.get("content-length", 0)) > limit:
                    raise SourceUnavailable(
                        "The WorldPop grid of this country is larger than the download limit",
                        "Raise exposure.population_max_download_mb in the configuration.",
                    )
                with tmp.open("wb") as fh:
                    for chunk in response.iter_bytes(1 << 20):
                        fh.write(chunk)
            tmp.replace(path)
        except httpx.HTTPError as exc:
            raise SourceUnavailable("The WorldPop grid could not be downloaded", str(exc)) from exc
        finally:
            tmp.unlink(missing_ok=True)
        return path

    def fetch(self, aoi: Aoi, grid: RasterGrid) -> Population:
        isos = [iso for iso, _ in countries_of(aoi.geometry)]
        params = {
            "iso": isos,
            "t": list(grid.transform)[:6],
            "s": list(grid.shape),
            "d": self.cfg.exposure.population_dataset,
            "y": self.cfg.exposure.population_year,
        }
        path = self.cache.path("worldpop", params, ".npz")
        detail = f"{self.cfg.exposure.population_dataset} {self.cfg.exposure.population_year}"
        if self.cache.fresh(path, self.cfg.cache_ttl_hours["static"]):
            self.cache.record("WorldPop", params, path, cached=True)
            with np.load(path) as z:
                return Population(z["people"], "worldpop", detail)

        people = np.zeros(grid.shape, dtype="float32")
        bounds = aoi.buffered_bounds(self.cfg.aoi.buffer_km + 0.3)
        for iso in isos:
            local = self._country_grid(self._file(iso)[0])
            try:
                with rasterio.open(local) as src:
                    window = pixel_window(src, bounds)
                    if window is None:
                        continue
                    counts = src.read(1, window=window).astype("float32")
                    if src.nodata is not None:
                        counts[counts == src.nodata] = 0
                    counts[~np.isfinite(counts) | (counts < 0)] = 0
                    transform, crs = src.window_transform(window), src.crs
            except RasterioIOError as exc:
                raise SourceUnavailable("The WorldPop grid could not be read", str(exc)) from exc
            part = np.zeros(grid.shape, dtype="float32")
            reproject(
                counts,
                part,
                src_transform=transform,
                src_crs=crs,
                dst_transform=grid.transform,
                dst_crs=grid.crs,
                resampling=Resampling.nearest,
            )
            share = np.zeros(grid.shape, dtype="float32")
            lat = (bounds[1] + bounds[3]) / 2
            src_area = (abs(transform.a) * 111320 * np.cos(np.radians(lat))) * (
                abs(transform.e) * 110574
            )
            share[:] = grid.cell_area / src_area
            people += part * share
        tmp = path.with_suffix(".part.npz")
        np.savez_compressed(tmp, people=people)
        tmp.replace(path)
        self.cache.record("WorldPop", params, path, cached=False)
        return Population(people, "worldpop", detail)


def population_from_buildings(
    centroids_xy: np.ndarray, grid: RasterGrid, occupancy: float
) -> Population:
    people = np.zeros(grid.shape, dtype="float32")
    if len(centroids_xy):
        row, col = grid.rowcol(centroids_xy[:, 0], centroids_xy[:, 1])
        ok = (row >= 0) & (row < grid.shape[0]) & (col >= 0) & (col < grid.shape[1])
        np.add.at(people, (row[ok], col[ok]), occupancy)
    return Population(people, "buildings", f"{len(centroids_xy)} OSM buildings x {occupancy}")


def fetch_population(
    provider: PopulationProvider, aoi: Aoi, grid: RasterGrid, centroids_xy: np.ndarray, occ: float
) -> Population:
    try:
        return provider.fetch(aoi, grid)
    except FloodLensError as exc:
        log.warning("Falling back to building counts for population: %s", exc.message)
        return population_from_buildings(centroids_xy, grid, occ)
