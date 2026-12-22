from __future__ import annotations

import json
import logging
import random
import time
from typing import Any

import httpx
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.geometry.base import BaseGeometry
from shapely.ops import polygonize, unary_union

from floodlens.config import ModelConfig
from floodlens.core.cache import FileCache
from floodlens.core.errors import SourceUnavailable

log = logging.getLogger(__name__)

NAME = "OpenStreetMap via Overpass"
FIRST_ROUND_S = 30


def element_geometry(el: dict[str, Any]) -> BaseGeometry | None:
    if el["type"] == "node":
        return Point(el["lon"], el["lat"])
    if el["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in el.get("geometry", []) if p]
        if len(pts) >= 4 and pts[0] == pts[-1]:
            poly = Polygon(pts)
            return poly if poly.is_valid else poly.buffer(0)
        return LineString(pts) if len(pts) >= 2 else None
    lines: dict[str, list[LineString]] = {"outer": [], "inner": []}
    for m in el.get("members", []):
        pts = [(p["lon"], p["lat"]) for p in m.get("geometry") or [] if p]
        if m["type"] == "way" and len(pts) >= 2:
            lines["inner" if m.get("role") == "inner" else "outer"].append(LineString(pts))
    outer = list(polygonize(unary_union(lines["outer"]))) if lines["outer"] else []
    if not outer:
        return None
    area = unary_union(outer)
    if lines["inner"]:
        area = area.difference(unary_union(list(polygonize(unary_union(lines["inner"])))))
    return area if isinstance(area, Polygon | MultiPolygon) and not area.is_empty else None


class Overpass:
    favourite: str | None = None

    def __init__(self, cache: FileCache, cfg: ModelConfig, user_agent: str, rounds: int = 3):
        self.cache = cache
        self.urls = sorted(cfg.sources.overpass_urls, key=lambda u: u != Overpass.favourite)
        self.timeout = cfg.sources.overpass_timeout_s
        self.ttl = cfg.cache_ttl_hours["osm"]
        self.rounds = rounds
        self.client = httpx.Client(
            headers={"User-Agent": user_agent}, timeout=self.timeout + 15, follow_redirects=True
        )

    def query(self, body: str) -> list[dict[str, Any]]:
        params = {"q": body}
        path = self.cache.path("overpass", params, ".json")
        if self.cache.fresh(path, self.ttl):
            self.cache.record(NAME, params, path, cached=True)
            return json.loads(path.read_text(encoding="utf-8"))
        self.cache.require_network(NAME)
        text = f"[out:json][timeout:{self.timeout}];{body}"
        failures: list[str] = []
        for attempt in range(self.rounds):
            wait = min(FIRST_ROUND_S, self.timeout) if attempt == 0 else self.timeout + 15
            for url in list(self.urls):
                host = httpx.URL(url).host
                try:
                    r = self.client.post(
                        url, data={"data": text}, timeout=httpx.Timeout(wait, connect=8)
                    )
                    data = r.json() if r.status_code == 200 and r.text.startswith("{") else None
                except (httpx.HTTPError, ValueError) as exc:
                    failures.append(f"{host}: {type(exc).__name__}")
                    continue
                if data is None or "error" in str(data.get("remark", "")).lower():
                    failures.append(f"{host}: HTTP {r.status_code}")
                    continue
                Overpass.favourite = url
                self.urls.sort(key=lambda u: u != url)
                self.cache.write_bytes(path, json.dumps(data["elements"]).encode())
                self.cache.record(NAME, params, path, cached=False)
                return data["elements"]
            if attempt < self.rounds - 1:
                time.sleep(5 * 2**attempt + random.random())
        raise SourceUnavailable(
            "OpenStreetMap (Overpass) did not answer",
            "; ".join(dict.fromkeys(failures)) + ". Public servers are often busy, try again soon.",
        )

    @staticmethod
    def bbox(bounds: tuple[float, float, float, float]) -> str:
        west, south, east, north = bounds
        return f"({south:.5f},{west:.5f},{north:.5f},{east:.5f})"

    def rivers(self, bounds: tuple[float, float, float, float]) -> list[dict[str, Any]]:
        box = self.bbox(bounds)
        return self.query(f'way["waterway"~"^(river|canal)$"]{box};out geom;')

    def tagged(
        self, bounds: tuple[float, float, float, float], tags: list[str]
    ) -> list[dict[str, Any]]:
        box = self.bbox(bounds)
        parts = []
        for tag in tags:
            key, value = tag.split("=", 1)
            parts.append(f'nwr["{key}"="{value}"]{box};')
        return self.query(f"({''.join(parts)});out geom;")

    def roads(
        self, bounds: tuple[float, float, float, float], way_filter: str
    ) -> list[dict[str, Any]]:
        return self.query(f"(way{way_filter}{self.bbox(bounds)};>;);out;")

    def buildings(self, bounds: tuple[float, float, float, float]) -> list[dict[str, Any]]:
        box = self.bbox(bounds)
        return self.query(f'(way["building"]{box};relation["building"]{box};);out geom;')
