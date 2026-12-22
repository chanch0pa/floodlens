from __future__ import annotations

import numpy as np
from rasterio.features import shapes, sieve
from scipy.ndimage import label
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from floodlens.core.geo import Aoi, RasterGrid, feature


def flood_depth(
    hand: np.ndarray, channel: np.ndarray, stage: float, min_depth: float = 0.05
) -> np.ndarray:
    depth = np.where(np.isnan(hand), 0.0, stage - hand)
    wet = depth > min_depth
    labels, count = label(wet, structure=np.ones((3, 3)))
    if count == 0:
        return np.zeros(hand.shape, dtype="float32")
    connected = np.zeros(count + 1, dtype=bool)
    connected[np.unique(labels[channel & wet])] = True
    connected[0] = False
    return np.where(connected[labels], depth, 0.0).astype("float32")


def flooding_stage(
    hand: np.ndarray, channel: np.ndarray, max_stage: float, step: float
) -> tuple[np.ndarray, np.ndarray]:
    starts = np.arange(0, max(max_stage, step), step)
    band = np.zeros(hand.shape, dtype="uint8")
    for i, start in enumerate(starts, start=1):
        wet = flood_depth(hand, channel, float(min(start + step, max_stage)), 0.0) > 0
        band[wet & (band == 0)] = i
    return band, starts


def stage_bands(
    hand: np.ndarray,
    channel: np.ndarray,
    max_stage: float,
    grid: RasterGrid,
    aoi: Aoi,
    step: float,
    min_patch: int,
    simplify_m: float,
) -> list[dict]:
    if max_stage <= 0:
        return []
    band, starts = flooding_stage(hand, channel, max_stage, step)
    band = sieve(band, size=max(1, min_patch), connectivity=8)
    features = []
    for i, start in enumerate(starts, start=1):
        mask = band == i
        if not mask.any():
            continue
        polys = [
            shape(g) for g, _ in shapes(mask.astype("uint8"), mask=mask, transform=grid.transform)
        ]
        merged = unary_union([p.simplify(simplify_m) for p in polys]).buffer(0)
        merged = merged.intersection(aoi.geometry_utm)
        if not merged.is_empty:
            features.append(feature(aoi.unproject(merged), {"from": round(float(start), 2)}))
    return features


def classify(depth: np.ndarray, breaks: list[float]) -> np.ndarray:
    out = np.zeros(depth.shape, dtype="uint8")
    for i, low in enumerate(breaks, start=1):
        out[depth > low] = i
    return out


def depth_polygons(
    depth: np.ndarray,
    grid: RasterGrid,
    aoi: Aoi,
    breaks: list[float],
    min_patch: int,
    simplify_m: float,
) -> tuple[list[dict], BaseGeometry]:
    classes = classify(depth, breaks)
    classes = sieve(classes, size=max(1, min_patch), connectivity=8)
    clip = aoi.geometry_utm
    features, all_parts = [], []
    for i, low in enumerate(breaks, start=1):
        mask = classes == i
        if not mask.any():
            continue
        polys = [
            shape(g) for g, _ in shapes(mask.astype("uint8"), mask=mask, transform=grid.transform)
        ]
        merged = unary_union([p.simplify(simplify_m) for p in polys]).buffer(0).intersection(clip)
        if merged.is_empty:
            continue
        high = breaks[i] if i < len(breaks) else None
        props = {
            "class": i,
            "depth_min": low,
            "depth_max": high,
            "area_km2": round(merged.area / 1e6, 3),
        }
        features.append(feature(aoi.unproject(merged), props))
        all_parts.append(merged)
    outline = unary_union(all_parts) if all_parts else shape({"type": "Polygon", "coordinates": []})
    return features, outline if outline.is_empty else aoi.unproject(outline)
