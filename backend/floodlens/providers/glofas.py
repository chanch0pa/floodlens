from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

import numpy as np

from floodlens.config import ModelConfig
from floodlens.core.errors import SourceUnavailable
from floodlens.core.http import Http

NAME = "Open-Meteo Flood API"
STATS = ("mean", "median", "max", "min", "p25", "p75")


@dataclass
class Series:
    time: list[date]
    values: np.ndarray
    lat: float
    lon: float


@dataclass
class Forecast:
    time: list[date]
    stats: dict[str, np.ndarray]
    members: np.ndarray | None
    lat: float = 0.0
    lon: float = 0.0
    notes: list[str] = field(default_factory=list)


def _array(values: list[float | None]) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in values], dtype=float)


def _days(daily: dict[str, Any]) -> list[date]:
    return [date.fromisoformat(t) for t in daily["time"]]


class Glofas:
    def __init__(self, http: Http, cfg: ModelConfig):
        self.http = http
        self.url = cfg.sources.glofas_url
        self.ttl = cfg.cache_ttl_hours

    def _get(self, params: dict[str, Any], ttl: float) -> list[dict[str, Any]]:
        data = self.http.json(NAME, self.url, params, ttl_hours=ttl)
        return data if isinstance(data, list) else [data]

    def daily(
        self, points: list[tuple[float, float]], start: date, end: date, model: str | None = None
    ) -> list[Series]:
        params: dict[str, Any] = {
            "latitude": ",".join(f"{lat:.4f}" for lat, _ in points),
            "longitude": ",".join(f"{lon:.4f}" for _, lon in points),
            "daily": "river_discharge",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        if model:
            params["models"] = model
        recent = (date.today() - end).days < 40
        out = []
        for item in self._get(params, self.ttl["forecast"] if recent else self.ttl["reanalysis"]):
            daily = item["daily"]
            key = next(k for k in daily if k.startswith("river_discharge"))
            out.append(
                Series(_days(daily), _array(daily[key]), item["latitude"], item["longitude"])
            )
        return out

    def forecast(self, lat: float, lon: float, days: int) -> Forecast:
        base = {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}", "forecast_days": days}
        stats = self._get(
            {**base, "daily": ",".join(f"river_discharge_{s}" for s in STATS)}, self.ttl["forecast"]
        )[0]
        daily = stats["daily"]
        result = Forecast(
            _days(daily),
            {s: _array(daily[f"river_discharge_{s}"]) for s in STATS},
            None,
            stats["latitude"],
            stats["longitude"],
        )
        try:
            ens = self._get(
                {**base, "daily": "river_discharge", "ensemble": "true"}, self.ttl["forecast"]
            )[0]["daily"]
        except SourceUnavailable:
            result.notes.append("ensemble_unavailable")
            return result
        members = [_array(ens[k]) for k in sorted(ens) if k.startswith("river_discharge_member")]
        if len(members) >= 10 and len(members[0]) == len(result.time):
            stacked = np.vstack(members)
            if not np.isnan(stacked).all():
                result.members = stacked
        if result.members is None:
            result.notes.append("ensemble_unavailable")
        return result
