from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from rasterio.features import rasterize
from scipy.ndimage import label, minimum_filter
from shapely.geometry import LineString, Point, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import linemerge, unary_union

from floodlens.core.geo import Aoi, RasterGrid
from floodlens.providers.copdem import Terrain
from floodlens.providers.overpass import element_geometry


@dataclass
class Channel:
    mask: np.ndarray
    level: np.ndarray
    line: BaseGeometry | None
    names: dict[str, str] = field(default_factory=dict)
    source: str = "osm"


def _identifiers(tags: dict[str, str], osm_id: int) -> set[str]:
    ids = {v for k, v in tags.items() if k in {"wikidata", "name"} or k.startswith("name:")}
    return ids or {f"way/{osm_id}"}


def _group_segments(tagged: list[tuple[set[str], int]]) -> dict[int, int]:
    parent = {i: i for _, i in tagged}

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[str, int] = {}
    for ids, i in tagged:
        for name in ids:
            if name in owner:
                parent[root(i)] = root(owner[name])
            else:
                owner[name] = i
    return {i: root(i) for i in parent}


def choose_river(
    ways: list[dict[str, Any]], aoi: Aoi, point: Point, snap_m: float
) -> tuple[BaseGeometry | None, dict[str, str]]:
    segments: list[tuple[LineString, dict[str, str], int]] = []
    for el in ways:
        geom = element_geometry(el)
        t = el.get("tags", {})
        if geom is None or t.get("tunnel") == "yes" or t.get("intermittent") == "yes":
            continue
        line = geom if isinstance(geom, LineString) else LineString(geom.exterior.coords)
        segments.append((aoi.project(line), t, el["id"]))
    root = _group_segments([(_identifiers(t, i), n) for n, (_, t, i) in enumerate(segments)])
    groups: dict[int, list[LineString]] = defaultdict(list)
    tags: dict[int, dict[str, str]] = {}
    for n, (line, t, _) in enumerate(segments):
        groups[root[n]].append(line)
        if len(t) > len(tags.get(root[n], {})):
            tags[root[n]] = t
    target = aoi.project(point)
    best: int | None = None
    best_score = 0.0
    for key, lines in groups.items():
        merged = unary_union(lines)
        distance = merged.distance(target)
        if distance > snap_m:
            continue
        score = merged.length * (1.5 - distance / snap_m)
        if tags[key].get("waterway") == "canal":
            score *= 0.2
        if score > best_score:
            best, best_score = key, score
    if best is None:
        return None, {}
    names = {k: v for k, v in tags[best].items() if k == "name" or k.startswith("name:")}
    merged = unary_union(groups[best])
    return (linemerge(merged) if merged.geom_type == "MultiLineString" else merged), names


def channel_mask(terrain: Terrain, line: BaseGeometry, reach_m: float = 1500) -> np.ndarray:
    grid = terrain.grid
    shape = grid.shape
    centre = rasterize([(line, 1)], shape, transform=grid.transform, all_touched=True).astype(bool)
    near = rasterize([(line.buffer(reach_m), 1)], shape, transform=grid.transform).astype(bool)
    water = (terrain.water >= 2) & near
    labels, _ = label(water | centre, structure=np.ones((3, 3)))
    touched = np.unique(labels[centre])
    return np.isin(labels, touched[touched > 0]) | centre


def water_level(dem: np.ndarray, mask: np.ndarray, grid: RasterGrid, window_m: float) -> np.ndarray:
    out = np.full(dem.shape, np.nan, dtype="float32")
    if not mask.any():
        return out
    low = minimum_filter(dem, size=5)
    rows, cols = np.nonzero(mask)
    size = max(1, round(window_m / grid.res))
    br, bc = rows // size, cols // size
    key = br.astype(np.int64) * (dem.shape[1] // size + 2) + bc
    order = np.argsort(key, kind="stable")
    uniq, start = np.unique(key[order], return_index=True)
    values = low[rows, cols][order]
    medians = np.array([np.median(v) for v in np.split(values, start[1:])])
    centres = np.array(
        [
            [r.mean(), c.mean()]
            for r, c in zip(
                np.split(rows[order], start[1:]), np.split(cols[order], start[1:]), strict=True
            )
        ]
    )
    if len(uniq) == 1:
        out[rows, cols] = medians[0]
        return out
    from scipy.spatial import cKDTree

    k = min(4, len(uniq))
    dist, idx = cKDTree(centres).query(np.column_stack([rows, cols]), k=k)
    weight = 1 / np.maximum(dist, 0.5) ** 2
    out[rows, cols] = (medians[idx] * weight).sum(1) / weight.sum(1)
    return out


def river_slope(
    line: BaseGeometry, level: np.ndarray, grid: RasterGrid, min_slope: float
) -> tuple[float, float]:
    extent = box(
        grid.transform.c,
        grid.transform.f + grid.transform.e * grid.shape[0],
        grid.transform.c + grid.transform.a * grid.shape[1],
        grid.transform.f,
    )
    clipped = line.intersection(extent)
    parts = [g for g in getattr(clipped, "geoms", [clipped]) if g.length > 0]
    if not parts:
        return 0.0, min_slope
    main = max(parts, key=lambda g: g.length)
    total = sum(p.length for p in parts)
    length = total if len(parts) < 3 else max(main.length, total * 0.6)
    s = np.arange(0, main.length, 250.0)
    pts = [main.interpolate(d) for d in s]
    z = grid.sample(level, [p.x for p in pts], [p.y for p in pts], fill=np.nan)
    row, col = grid.rowcol(np.array([p.x for p in pts]), np.array([p.y for p in pts]))
    ok = (row >= 0) & (col >= 0) & (row < grid.shape[0]) & (col < grid.shape[1])
    z[ok] = level[row[ok], col[ok]]
    good = ~np.isnan(z) & ok
    if good.sum() < 4:
        return length, min_slope
    slope = abs(float(np.polyfit(s[good], z[good], 1)[0]))
    return length, max(slope, min_slope)
