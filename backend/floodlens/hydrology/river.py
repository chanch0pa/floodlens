from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np
from shapely.geometry import Point

from floodlens.config import ModelConfig
from floodlens.core.errors import NoRiverFound
from floodlens.core.geo import Aoi, haversine_km
from floodlens.providers.glofas import Glofas

CHUNK = 60


@dataclass
class RiverPoint:
    lat: float
    lon: float
    mean_discharge: float
    selected_by: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "lat": round(self.lat, 4),
            "lon": round(self.lon, 4),
            "mean_discharge": round(self.mean_discharge, 2),
            "selected_by": self.selected_by,
        }


def sample_points(aoi: Aoi, step: float) -> list[tuple[float, float]]:
    west, south, east, north = aoi.geometry.bounds
    lats = np.arange(np.floor(south / step) * step + step / 2, north + step / 2, step)
    lons = np.arange(np.floor(west / step) * step + step / 2, east + step / 2, step)
    near = aoi.geometry.buffer(step / 2)
    points = [(float(a), float(o)) for a in lats for o in lons if near.contains(Point(o, a))]
    c = aoi.geometry.centroid
    return points or [(c.y, c.x)]


def _year_range(cfg: ModelConfig, today: date) -> tuple[date, date]:
    year = today.year - cfg.river.search_year_offset
    return date(year, 1, 1), date(year, 12, 31)


def find_river(
    aoi: Aoi,
    provider: Glofas,
    cfg: ModelConfig,
    user_point: tuple[float, float] | None = None,
    today: date | None = None,
) -> RiverPoint:
    start, end = _year_range(cfg, today or date.today())
    points = [user_point] if user_point else sample_points(aoi, cfg.river.grid_step_deg)
    cells: dict[tuple[float, float], float] = {}
    for i in range(0, len(points), CHUNK):
        for series in provider.daily(points[i : i + CHUNK], start, end):
            if not np.isnan(series.values).all():
                cells[(series.lat, series.lon)] = float(np.nanmean(series.values))
    if not cells:
        raise NoRiverFound("GloFAS has no discharge data here", "Move the area to a larger river.")
    best = max(cells.values())
    if best < cfg.river.min_mean_discharge:
        raise NoRiverFound(
            f"The largest river here averages only {best:.2f} m³/s",
            "Global forecasts do not resolve small streams. Choose an area with a larger river.",
        )
    centre = aoi.geometry.centroid
    similar = [c for c, q in cells.items() if q >= best * cfg.river.near_peak_ratio]
    lat, lon = min(similar, key=lambda c: haversine_km(Point(c[1], c[0]), centre))
    return RiverPoint(lat, lon, cells[(lat, lon)], "user" if user_point else "auto")
