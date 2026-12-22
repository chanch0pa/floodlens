from __future__ import annotations

import logging
import math
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.errors import RasterioIOError
from rasterio.warp import reproject
from rasterio.windows import Window

from floodlens.config import ModelConfig
from floodlens.core.cache import FileCache
from floodlens.core.errors import SourceUnavailable
from floodlens.core.geo import WGS84, Aoi, RasterGrid
from floodlens.core.http import Http

log = logging.getLogger(__name__)

GDAL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MAX_RETRY": "4",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "GDAL_HTTP_TIMEOUT": "60",
    "GDAL_HTTP_MULTIPLEX": "YES",
    "AWS_NO_SIGN_REQUEST": "YES",
}


def pixel_window(src, bounds: tuple[float, float, float, float], pad: int = 2) -> Window | None:
    west, south, east, north = bounds
    t = src.transform
    c0 = max(0, math.floor((west - t.c) / t.a) - pad)
    c1 = min(src.width, math.ceil((east - t.c) / t.a) + pad)
    r0 = max(0, math.floor((north - t.f) / t.e) - pad)
    r1 = min(src.height, math.ceil((south - t.f) / t.e) + pad)
    return Window(c0, r0, c1 - c0, r1 - r0) if c1 > c0 and r1 > r0 else None


@dataclass
class Terrain:
    grid: RasterGrid
    dem: np.ndarray
    water: np.ndarray


def tile_name(lat: int, lon: int) -> str:
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00"


def tiles_for(bounds: tuple[float, float, float, float]) -> list[tuple[int, int]]:
    west, south, east, north = bounds
    return [
        (lat, lon)
        for lat in range(math.floor(south), math.ceil(north))
        for lon in range(math.floor(west), math.ceil(east))
    ]


class CopernicusDem:
    def __init__(self, http: Http, cache: FileCache, cfg: ModelConfig):
        self.http = http
        self.cache = cache
        self.base = cfg.sources.dem_url
        self.ttl = cfg.cache_ttl_hours["static"]
        self.res = cfg.terrain.resolution_m

    def _exists(self, lat: int, lon: int) -> bool:
        name = tile_name(lat, lon)
        url = f"{self.base}/?prefix={name}_DEM/{name}_DEM.tif&max-keys=1"
        return "<Key>" in self.http.request("Copernicus DEM", "GET", url).text

    def _window(self, url: str, bounds: tuple[float, float, float, float]):
        with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{url}") as src:
            window = pixel_window(src, bounds)
            return src.read(1, window=window), src.window_transform(window), src.crs

    def fetch(self, aoi: Aoi, buffer_km: float) -> Terrain:
        area = aoi.buffered_utm(buffer_km)
        minx, miny, maxx, maxy = area.bounds
        res = self.res
        minx, maxy = math.floor(minx / res) * res, math.ceil(maxy / res) * res
        shape = (math.ceil((maxy - miny) / res), math.ceil((maxx - minx) / res))
        transform = Affine(res, 0, minx, 0, -res, maxy)
        grid = RasterGrid(transform, shape, aoi.crs)
        params = {"t": list(transform)[:6], "s": list(shape), "crs": aoi.crs.to_epsg(), "v": 2}
        path = self.cache.path("copernicus-dem", params, ".npz")
        if self.cache.fresh(path, self.ttl):
            self.cache.record("Copernicus DEM GLO-30", params, path, cached=True)
            with np.load(path) as z:
                return Terrain(grid, z["dem"], z["water"])

        self.cache.require_network("Copernicus DEM")
        bounds = aoi.buffered_bounds(buffer_km + 0.3)
        tiles = [t for t in tiles_for(bounds) if self._exists(*t)]
        if not tiles:
            raise SourceUnavailable(
                "Copernicus DEM has no elevation tiles for this area",
                "Open sea and a few countries are not covered by the public dataset.",
            )
        dem = np.full(shape, np.nan, dtype="float32")
        water = np.zeros(shape, dtype="uint8")

        def load(job: tuple[tuple[int, int], str]):
            (lat, lon), layer = job
            name = tile_name(lat, lon)
            folder = f"{self.base}/{name}_DEM"
            url = (
                f"{folder}/{name}_DEM.tif"
                if layer == "dem"
                else (f"{folder}/AUXFILES/{name}_WBM.tif")
            )
            clip = (
                max(bounds[0], lon),
                max(bounds[1], lat),
                min(bounds[2], lon + 1),
                min(bounds[3], lat + 1),
            )
            return layer, self._window(url, clip)

        jobs = [(t, layer) for t in tiles for layer in ("dem", "wbm")]
        try:
            with ThreadPoolExecutor(6) as pool:
                parts = list(pool.map(load, jobs))
        except RasterioIOError as exc:
            raise SourceUnavailable("Copernicus DEM tiles could not be read", str(exc)) from exc

        for layer, (data, src_transform, src_crs) in parts:
            is_dem = layer == "dem"
            part = np.full(shape, np.nan if is_dem else 0, dtype="float32")
            reproject(
                data.astype("float32"),
                part,
                src_transform=src_transform,
                src_crs=src_crs or WGS84,
                dst_transform=transform,
                dst_crs=aoi.crs,
                resampling=Resampling.bilinear if is_dem else Resampling.nearest,
                dst_nodata=np.nan if is_dem else 0,
            )
            if is_dem:
                np.copyto(dem, part, where=~np.isnan(part))
            else:
                np.maximum(water, part.astype("uint8"), out=water)
        gaps = np.isnan(dem)
        if gaps.any():
            from scipy.ndimage import distance_transform_edt

            dist, idx = distance_transform_edt(gaps, return_indices=True)
            filled = dem[tuple(idx)]
            dem = np.where(gaps & (dist > 3), 0.0, filled).astype("float32")
        tmp = path.with_suffix(".part.npz")
        np.savez_compressed(tmp, dem=dem, water=water)
        tmp.replace(path)
        self.cache.record("Copernicus DEM GLO-30", params, path, cached=False)
        return Terrain(grid, dem, water)
