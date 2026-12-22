from __future__ import annotations

import json
import logging
import random
import time
from typing import Any

import httpx

from floodlens.core.cache import FileCache
from floodlens.core.errors import InvalidInput, SourceUnavailable

log = logging.getLogger(__name__)

RETRYABLE = {429, 500, 502, 503, 504}


class Http:
    def __init__(
        self, cache: FileCache, user_agent: str, attempts: int = 4, base_delay: float = 1.5
    ):
        self.cache = cache
        self.user_agent = user_agent
        self.attempts = attempts
        self.base_delay = base_delay
        self.client = httpx.Client(
            headers={"User-Agent": user_agent}, timeout=60, follow_redirects=True
        )

    def request(self, source: str, method: str, url: str, **kwargs: Any) -> httpx.Response:
        self.cache.require_network(source)
        last = "no response"
        for attempt in range(self.attempts):
            try:
                response = self.client.request(method, url, **kwargs)
            except httpx.HTTPError as exc:
                last = type(exc).__name__
            else:
                if response.status_code < 400:
                    return response
                last = f"HTTP {response.status_code}"
                if response.status_code not in RETRYABLE:
                    detail = response.text[:300]
                    if response.status_code == 400:
                        raise InvalidInput(f"{source} rejected the request: {detail}")
                    raise SourceUnavailable(f"{source} answered {last}", detail)
                if response.status_code == 429 and "minute" in response.text.lower():
                    log.info("%s asked us to slow down, waiting one minute", source)
                    time.sleep(61)
                    continue
            if attempt < self.attempts - 1:
                time.sleep(self.base_delay * 2**attempt + random.random())
        raise SourceUnavailable(
            f"{source} did not answer after {self.attempts} attempts ({last})",
            "The service may be busy. Try again in a few minutes.",
        )

    def json(
        self,
        source: str,
        url: str,
        params: dict[str, Any] | None = None,
        *,
        ttl_hours: float,
        body: Any = None,
    ) -> Any:
        key = {"url": url, "params": params, "body": body}
        path = self.cache.path(source.lower().replace(" ", "-"), key, ".json")
        if self.cache.fresh(path, ttl_hours):
            self.cache.record(source, key, path, cached=True)
            return json.loads(path.read_text(encoding="utf-8"))
        if body is None:
            response = self.request(source, "GET", url, params=params)
        else:
            response = self.request(source, "POST", url, json=body)
        data = response.json()
        self.cache.write_bytes(path, json.dumps(data).encode())
        self.cache.record(source, key, path, cached=False)
        return data
