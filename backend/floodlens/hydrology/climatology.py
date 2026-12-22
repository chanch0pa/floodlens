from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np
from scipy.stats import genextreme, gumbel_r

from floodlens.core.errors import NotEnoughData


@dataclass
class Fit:
    dist: str
    params: tuple[float, ...]

    def _frozen(self):
        return genextreme(*self.params) if self.dist == "gev" else gumbel_r(*self.params)

    def level(self, period: float) -> float:
        return max(0.0, float(self._frozen().ppf(1 - 1 / period)))

    def period(self, discharge: float) -> float:
        p = float(self._frozen().cdf(discharge))
        return min(1000.0, 1 / max(1 - p, 1e-3))


@dataclass
class Climatology:
    years: list[int]
    annual_max: np.ndarray
    median_flow: float
    fit: Fit
    levels: dict[int, tuple[float, float, float]]

    def as_dict(self) -> dict[str, Any]:
        return {
            "first_year": self.years[0],
            "last_year": self.years[-1],
            "median_flow": round(self.median_flow, 2),
            "annual_max": [
                {"year": y, "q": round(float(q), 1)}
                for y, q in zip(self.years, self.annual_max, strict=True)
            ],
            "distribution": self.fit.dist,
            "parameters": [round(p, 5) for p in self.fit.params],
            "return_levels": [
                {"rp": rp, "q": round(q, 1), "low": round(lo, 1), "high": round(hi, 1)}
                for rp, (q, lo, hi) in self.levels.items()
            ],
        }


def annual_maxima(
    time: list[date], values: np.ndarray, last_year: int, min_days: int
) -> tuple[list[int], np.ndarray]:
    years = np.array([t.year for t in time])
    out_years, out = [], []
    for year in np.unique(years):
        v = values[(years == year) & ~np.isnan(values)]
        if year <= last_year and len(v) >= min_days:
            out_years.append(int(year))
            out.append(v.max())
    return out_years, np.array(out)


def fit_extremes(maxima: np.ndarray, max_abs_shape: float = 0.5) -> Fit:
    spread = float(np.std(maxima))
    if spread < 1e-6:
        return Fit("gumbel", (float(maxima.mean()), 1e-3))
    loc, scale = gumbel_r.fit(maxima)
    try:
        shape, g_loc, g_scale = genextreme.fit(maxima, 0.0, loc=loc, scale=scale)
        if abs(shape) <= max_abs_shape and g_scale > 0 and np.isfinite([g_loc, g_scale]).all():
            return Fit("gev", (float(shape), float(g_loc), float(g_scale)))
    except Exception:
        pass
    return Fit("gumbel", (float(loc), float(scale)))


def bootstrap_levels(
    maxima: np.ndarray, periods: list[int], n: int, max_abs_shape: float, seed: int = 0
) -> dict[int, tuple[float, float]]:
    rng = np.random.default_rng(seed)
    draws = np.empty((n, len(periods)))
    for i in range(n):
        fit = fit_extremes(rng.choice(maxima, len(maxima)), max_abs_shape)
        draws[i] = [fit.level(p) for p in periods]
    low, high = np.percentile(draws, [10, 90], axis=0)
    return {p: (float(low[i]), float(high[i])) for i, p in enumerate(periods)}


def build_climatology(
    time: list[date],
    values: np.ndarray,
    *,
    last_year: int,
    periods: list[int],
    bootstrap: int = 300,
    min_days: int = 330,
    min_years: int = 12,
    max_abs_shape: float = 0.5,
) -> Climatology:
    years, maxima = annual_maxima(time, values, last_year, min_days)
    if len(years) < min_years:
        raise NotEnoughData(
            f"Only {len(years)} complete years of discharge exist here, {min_years} are needed",
            "Return periods from such a short record would be guesses.",
        )
    fit = fit_extremes(maxima, max_abs_shape)
    ranges = bootstrap_levels(maxima, periods, bootstrap, max_abs_shape)
    levels = {}
    for p in periods:
        q = fit.level(p)
        lo, hi = ranges[p]
        levels[p] = (q, min(lo, q), max(hi, q))
    return Climatology(years, maxima, float(np.nanmedian(values)), fit, levels)
