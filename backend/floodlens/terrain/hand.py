from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
from pyproj import Proj
from shapely.geometry import Point

from floodlens.config import ModelConfig
from floodlens.core.errors import NoRiverFound
from floodlens.core.geo import Aoi
from floodlens.providers.copdem import Terrain
from floodlens.terrain.channel import Channel, channel_mask, choose_river, water_level

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from pysheds.grid import Grid
    from pysheds.sview import Raster, ViewFinder


@dataclass
class HandResult:
    hand: np.ndarray
    channel: Channel
    drains_to: np.ndarray
    accumulation: np.ndarray


def flow_routing(dem: np.ndarray, terrain: Terrain, burn: np.ndarray):
    grid = terrain.grid
    view = ViewFinder(
        affine=grid.transform, shape=dem.shape, crs=Proj(grid.crs), nodata=np.float64(-9999)
    )
    flow = Grid(viewfinder=view)
    raster = Raster(dem.astype("float64") - burn, viewfinder=view)
    filled = flow.fill_depressions(flow.fill_pits(raster))
    fdir = flow.flowdir(flow.resolve_flats(filled))
    return flow, view, fdir, np.asarray(flow.accumulation(fdir))


def drainage_index(flow, view, fdir, dem: np.ndarray, mask: np.ndarray) -> np.ndarray:
    index = flow.compute_hand(
        fdir,
        Raster(dem.astype("float64"), viewfinder=view),
        Raster(mask, viewfinder=ViewFinder(view.affine, view.shape, np.bool_(False), crs=view.crs)),
        return_index=True,
    )
    index = np.asarray(index).astype(np.int64)
    index[mask] = np.flatnonzero(mask.ravel())
    return index


def compute_hand(
    terrain: Terrain, aoi: Aoi, rivers: list[dict], point: Point, cfg: ModelConfig
) -> HandResult:
    dem, grid = terrain.dem, terrain.grid
    line, names = choose_river(rivers, aoi, point, cfg.river.snap_km * 1000)
    if line is not None:
        mask = channel_mask(terrain, line)
        burn = np.where(mask, cfg.terrain.burn_depth_m, 0.0)
        flow, view, fdir, acc = flow_routing(dem, terrain, burn)
        source = "osm"
    else:
        flow, view, fdir, acc = flow_routing(dem, terrain, np.zeros_like(dem))
        target = aoi.project(point)
        rows, cols = np.indices(grid.shape)
        x = grid.transform.c + (cols + 0.5) * grid.transform.a
        y = grid.transform.f + (rows + 0.5) * grid.transform.e
        near = np.hypot(x - target.x, y - target.y) <= cfg.river.snap_km * 1000
        if not near.any():
            raise NoRiverFound("The river point lies outside the area")
        peak = acc[near].max()
        if peak * grid.cell_area < cfg.terrain.channel_threshold_km2 * 1e6:
            raise NoRiverFound(
                "No river channel was found near the forecast point",
                "Move the river point onto the river or enlarge the area.",
            )
        mask = acc >= peak * 0.5
        source = "dem"

    reference = mask
    if cfg.terrain.reference == "all_channels":
        reference = mask | (acc * grid.cell_area >= cfg.terrain.channel_threshold_km2 * 1e6)
    level = water_level(dem, reference, grid, cfg.terrain.water_level_window_m)
    index = drainage_index(flow, view, fdir, dem, reference)
    index_main = np.where((index >= 0) & mask.ravel()[np.clip(index, 0, None)], index, -1)
    hand = np.full(dem.shape, np.nan, dtype="float32")
    has = index_main >= 0
    hand[has] = np.maximum(dem[has] - level.ravel()[index_main[has]], 0)
    hand[mask] = 0
    return HandResult(hand, Channel(mask, level, line, names, source), index_main, acc)
