from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class ReachGeometry:
    stage: np.ndarray
    volume: np.ndarray
    bed_area: np.ndarray
    length: float
    slope: float


@dataclass
class RatingCurve:
    stage: np.ndarray
    discharge: np.ndarray
    manning_n: float
    base_flow: float
    length: float
    slope: float

    def stage_for(self, discharge: float) -> tuple[float, bool]:
        if discharge <= self.discharge[0]:
            return 0.0, False
        if discharge >= self.discharge[-1]:
            return float(self.stage[-1]), True
        return float(np.interp(discharge, self.discharge, self.stage)), False

    def as_dict(self) -> dict[str, Any]:
        keep = slice(None, None, 5)
        return {
            "stage": [round(float(x), 2) for x in self.stage[keep]],
            "discharge": [round(float(x), 1) for x in self.discharge[keep]],
            "manning_n": self.manning_n,
            "base_flow": round(self.base_flow, 2),
            "reach_length_km": round(self.length / 1000, 1),
            "slope": float(f"{self.slope:.3g}"),
        }


def terrain_slope(dem: np.ndarray, res: float) -> np.ndarray:
    gy, gx = np.gradient(dem, res)
    return np.hypot(gx, gy)


def reach_geometry(
    hand: np.ndarray,
    in_reach: np.ndarray,
    dem_slope: np.ndarray,
    cell_area: float,
    length: float,
    slope: float,
    max_stage: float,
    step: float,
) -> ReachGeometry:
    use = in_reach & ~np.isnan(hand) & (hand < max_stage)
    h = hand[use].astype("float64")
    bed = cell_area * np.sqrt(1 + dem_slope[use].astype("float64") ** 2)
    order = np.argsort(h)
    h, bed = h[order], bed[order]
    stage = np.round(np.arange(0, max_stage + step / 2, step), 6)
    count = np.searchsorted(h, stage, side="left")
    count[0] = np.searchsorted(h, 0.0, side="right")
    cum_h = np.concatenate([[0.0], np.cumsum(h)])
    cum_bed = np.concatenate([[0.0], np.cumsum(bed)])
    volume = (stage * count - cum_h[count]) * cell_area
    return ReachGeometry(stage, volume, cum_bed[count], length, slope)


def rating_curve(
    geo: ReachGeometry, manning_n: float, base_flow: float = 0.0, bathymetry: bool = True
) -> RatingCurve:
    area = geo.volume / geo.length
    perimeter = np.maximum(geo.bed_area / geo.length, 1e-6)
    k = np.sqrt(geo.slope) / manning_n
    if bathymetry and base_flow > 0:
        area = area + (base_flow / k * perimeter[0] ** (2 / 3)) ** (3 / 5)
    radius = area / perimeter
    q = k * area * radius ** (2 / 3)
    q = np.maximum.accumulate(q)
    return RatingCurve(geo.stage, q, manning_n, base_flow, geo.length, geo.slope)
