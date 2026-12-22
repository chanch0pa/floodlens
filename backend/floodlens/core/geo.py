from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from affine import Affine
from pyproj import CRS, Geod, Transformer
from shapely import STRtree, to_geojson
from shapely.geometry import Point, box, mapping, shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform as shapely_transform
from shapely.ops import unary_union

from floodlens.core.errors import InvalidInput

GEOD = Geod(ellps="WGS84")
WGS84 = CRS.from_epsg(4326)
COUNTRIES = Path(__file__).parent.parent / "data" / "countries.geojson"


def geodesic_area_km2(geom: BaseGeometry) -> float:
    return abs(GEOD.geometry_area_perimeter(geom)[0]) / 1e6


def utm_crs(lon: float, lat: float) -> CRS:
    zone = min(60, int((lon + 180) // 6) + 1)
    return CRS.from_epsg((32600 if lat >= 0 else 32700) + zone)


@dataclass(frozen=True)
class Aoi:
    geometry: BaseGeometry
    name: str = ""

    @classmethod
    def from_geojson(cls, data: dict[str, Any], name: str = "", max_area_km2: float = 2500) -> Aoi:
        raw = data.get("geometry", data)
        if data.get("type") == "FeatureCollection":
            raise InvalidInput("Send one polygon, not a collection")
        try:
            geom = shape(raw)
        except Exception as exc:
            raise InvalidInput("The area is not valid GeoJSON") from exc
        if geom.geom_type not in {"Polygon", "MultiPolygon"} or geom.is_empty:
            raise InvalidInput("The area must be a polygon")
        if not geom.is_valid:
            raise InvalidInput("The polygon crosses itself", "Redraw it without crossing lines.")
        west, south, east, north = geom.bounds
        if west < -180 or east > 180 or south < -80 or north > 84:
            raise InvalidInput("Coordinates must be longitude and latitude, between 80°S and 84°N")
        aoi = cls(geom, name)
        if aoi.area_km2 > max_area_km2:
            raise InvalidInput(
                f"The area is {aoi.area_km2:,.0f} km², the limit is {max_area_km2:,.0f} km²",
                "Draw a smaller area around the river.",
            )
        if aoi.area_km2 < 1:
            raise InvalidInput("The area is smaller than 1 km²", "Draw a larger area.")
        return aoi

    @classmethod
    def from_bbox(cls, bbox: tuple[float, float, float, float], name: str = "", **kw: Any) -> Aoi:
        return cls.from_geojson(mapping(box(*bbox)), name, **kw)

    @cached_property
    def area_km2(self) -> float:
        return geodesic_area_km2(self.geometry)

    @cached_property
    def crs(self) -> CRS:
        c = self.geometry.centroid
        return utm_crs(c.x, c.y)

    @cached_property
    def to_utm(self) -> Transformer:
        return Transformer.from_crs(WGS84, self.crs, always_xy=True)

    @cached_property
    def to_wgs(self) -> Transformer:
        return Transformer.from_crs(self.crs, WGS84, always_xy=True)

    def project(self, geom: BaseGeometry) -> BaseGeometry:
        return shapely_transform(self.to_utm.transform, geom)

    def unproject(self, geom: BaseGeometry) -> BaseGeometry:
        return shapely_transform(self.to_wgs.transform, geom)

    @cached_property
    def geometry_utm(self) -> BaseGeometry:
        return self.project(self.geometry)

    def buffered_utm(self, km: float) -> BaseGeometry:
        return box(*self.geometry_utm.bounds).buffer(km * 1000, join_style="mitre")

    def buffered_bounds(self, km: float) -> tuple[float, float, float, float]:
        return self.unproject(self.buffered_utm(km).segmentize(2000)).bounds


@dataclass(frozen=True)
class RasterGrid:
    transform: Affine
    shape: tuple[int, int]
    crs: CRS

    @property
    def cell_area(self) -> float:
        return abs(self.transform.a * self.transform.e)

    @property
    def res(self) -> float:
        return abs(self.transform.a)

    def rowcol(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        col = np.floor((np.asarray(x) - self.transform.c) / self.transform.a).astype(int)
        row = np.floor((np.asarray(y) - self.transform.f) / self.transform.e).astype(int)
        return row, col

    def sample(self, data: np.ndarray, x: Any, y: Any, fill: float = 0.0) -> np.ndarray:
        row, col = self.rowcol(x, y)
        ok = (row >= 0) & (row < self.shape[0]) & (col >= 0) & (col < self.shape[1])
        out = np.full(row.shape, fill, dtype=float)
        out[ok] = data[row[ok], col[ok]]
        return np.where(np.isnan(out), fill, out)


def round_coords(geom: BaseGeometry, digits: int = 5) -> dict[str, Any]:

    def trim(c: Any) -> Any:
        if isinstance(c[0], int | float):
            return [round(c[0], digits), round(c[1], digits)]
        return [trim(x) for x in c]

    data = json.loads(to_geojson(geom))
    if data["type"] == "GeometryCollection":
        parts = [g for g in geom.geoms if g.geom_type in {"Polygon", "MultiPolygon"}]
        data = json.loads(to_geojson(unary_union(parts)))
    if data["coordinates"]:
        data["coordinates"] = trim(data["coordinates"])
    return data


def feature(geom: BaseGeometry, properties: dict[str, Any]) -> dict[str, Any]:
    return {"type": "Feature", "properties": properties, "geometry": round_coords(geom)}


def collection(features: list[dict[str, Any]]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": features}


@lru_cache
def _countries() -> tuple[STRtree, list[tuple[str, str]], list[BaseGeometry]]:
    data = json.loads(COUNTRIES.read_text(encoding="utf-8"))
    geoms = [shape(f["geometry"]) for f in data["features"]]
    names = [(f["properties"]["iso3"], f["properties"]["name"]) for f in data["features"]]
    return STRtree(geoms), names, geoms


def countries_of(geom: BaseGeometry) -> list[tuple[str, str]]:
    tree, names, geoms = _countries()
    hits = tree.query(geom, predicate="intersects")
    if len(hits) == 0:
        hits = [tree.nearest(geom.centroid)]
    ranked = sorted(hits, key=lambda i: geoms[i].intersection(geom).area, reverse=True)
    return [names[i] for i in ranked]


def haversine_km(a: Point, b: Point) -> float:
    lat1, lat2 = math.radians(a.y), math.radians(b.y)
    dlat, dlon = lat2 - lat1, math.radians(b.x - a.x)
    s = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(s))
