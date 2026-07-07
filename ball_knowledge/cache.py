"""Content-addressed parquet cache for raw pulls (see ``docs/EVENT_INGEST_SPEC.md`` §2).

Keys are a short SHA-256 over the inputs that determine the data (source, kind,
identifiers, loader version), so a re-run with identical inputs hits the cache and
never re-fetches. Cache lives under ``data/cache/`` (git-ignored).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

DEFAULT_CACHE_DIR = Path("data/cache")


def content_key(*parts: object) -> str:
    """Deterministic short hash identifying a cached artifact by its inputs."""
    payload = "\x1f".join(str(p) for p in parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def cache_path(key: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Filesystem path for a cache key."""
    return cache_dir / f"{key}.parquet"


def load(key: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> pd.DataFrame | None:
    """Return the cached frame for ``key``, or ``None`` on a miss."""
    path = cache_path(key, cache_dir)
    return pd.read_parquet(path) if path.exists() else None


def store(df: pd.DataFrame, key: str, cache_dir: Path = DEFAULT_CACHE_DIR) -> Path:
    """Write ``df`` to the cache under ``key`` and return the path."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_path(key, cache_dir)
    df.to_parquet(path, index=False)
    return path
