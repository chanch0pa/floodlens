from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np

from floodlens.hydrology.climatology import Climatology
from floodlens.providers.glofas import Forecast


@dataclass
class Scenario:
    id: str
    kind: str
    peak: float
    peak_date: date | None
    return_period: float
    probability: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "peak_discharge": round(self.peak, 1),
            "peak_date": self.peak_date.isoformat() if self.peak_date else None,
            "return_period": round(self.return_period, 1),
            "probability": None if self.probability is None else round(self.probability, 3),
        }


def peak_of(time: list[date], values: np.ndarray) -> tuple[float, date]:
    i = int(np.nanargmax(values))
    return float(values[i]), time[i]


def exceedance(fc: Forecast, clim: Climatology) -> dict[str, Any]:
    if fc.members is None:
        return {"available": False, "by_day": {}, "any_day": {}}
    member_peak = np.nanmax(fc.members, axis=1)
    by_day, any_day = {}, {}
    for rp, (q, _, _) in clim.levels.items():
        by_day[str(rp)] = [round(float(x), 3) for x in np.nanmean(fc.members >= q, axis=0)]
        any_day[str(rp)] = round(float(np.mean(member_peak >= q)), 3)
    return {"available": True, "members": len(fc.members), "by_day": by_day, "any_day": any_day}


def design_scenarios(clim: Climatology, periods: list[int]) -> list[Scenario]:
    return [Scenario(f"rp{p}", "design", clim.fit.level(p), None, float(p), None) for p in periods]


def forecast_scenarios(fc: Forecast, clim: Climatology, design: list[int]) -> list[Scenario]:
    out = []
    member_peak = None if fc.members is None else np.nanmax(fc.members, axis=1)
    for sid in ("median", "p75", "max"):
        q, day = peak_of(fc.time, fc.stats[sid])
        prob = None if member_peak is None else float(np.mean(member_peak >= q))
        out.append(Scenario(sid, "forecast", q, day, clim.fit.period(q), prob))
    return out + design_scenarios(clim, design)


def replay_scenarios(
    time: list[date], values: np.ndarray, clim: Climatology, design: list[int]
) -> list[Scenario]:
    q, day = peak_of(time, values)
    first = Scenario("reanalysis", "reanalysis", q, day, clim.fit.period(q), None)
    return [first, *design_scenarios(clim, design)]
