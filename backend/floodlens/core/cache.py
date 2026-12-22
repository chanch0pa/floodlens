from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from floodlens.core.errors import SourceUnavailable

_provenance: ContextVar[list[dict[str, Any]] | None] = ContextVar("provenance", default=None)


def start_provenance() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    _provenance.set(records)
    return records


def digest(value: Any) -> str:
    raw = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


class FileCache:
    def __init__(self, root: Path, offline: bool = False):
        self.root = root
        self.offline = offline

    def path(self, namespace: str, params: Any, suffix: str) -> Path:
        folder = self.root / namespace
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{digest(params)[:24]}{suffix}"

    def fresh(self, path: Path, ttl_hours: float) -> bool:
        if not path.exists():
            return False
        return self.offline or time.time() - path.stat().st_mtime < ttl_hours * 3600

    def require_network(self, source: str) -> None:
        if self.offline:
            raise SourceUnavailable(
                f"{source} is needed but the server is in offline mode",
                "Unset FLOODLENS_OFFLINE to allow downloads.",
            )

    def write_bytes(self, path: Path, data: bytes) -> None:
        tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:8]}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)

    def record(self, source: str, params: Any, path: Path, cached: bool) -> None:
        records = _provenance.get()
        if records is None:
            return
        fetched = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        records.append(
            {
                "source": source,
                "params_hash": digest(params)[:24],
                "sha256": file_digest(path),
                "retrieved_at": fetched.isoformat(timespec="seconds"),
                "from_cache": cached,
            }
        )
