"""StatsBomb ingest — thin wrapper over socceraction's ``StatsBombLoader``.

``StatsBombLoader`` is backed by StatsBomb's open data (statsbombpy under the hood)
and returns events already in the schema SPADL conversion expects, so we build on it
rather than hand-mapping raw statsbombpy columns. The socceraction import is **lazy**
so this module (and its unit tests) load without socceraction installed — CI relies
on that.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ball_knowledge import cache
from ball_knowledge.config import STATSBOMB

# Bump when loader behavior changes, to invalidate the content-addressed cache.
LOADER_VERSION = "sb-remote-1"


def loader():  # noqa: ANN201 — returns socceraction StatsBombLoader (untyped dep)
    """Construct a ``StatsBombLoader`` pointed at the public open data."""
    from socceraction.data.statsbomb import StatsBombLoader

    return StatsBombLoader(getter="remote")


def resolve_comp_season(
    competitions: pd.DataFrame, competition: str, season: str
) -> tuple[int, int]:
    """Resolve human names to ``(competition_id, season_id)`` — case-insensitive.

    Pure (no network): pass the loader's ``competitions()`` frame in, so it is
    unit-testable. Raises ``LookupError`` on a miss.
    """
    mask = competitions["competition_name"].str.casefold().eq(competition.casefold()) & (
        competitions["season_name"].str.casefold().eq(season.casefold())
    )
    hits = competitions[mask]
    if hits.empty:
        raise LookupError(f"{competition!r} / {season!r} not in StatsBomb competitions index")
    row = hits.iloc[0]
    return int(row["competition_id"]), int(row["season_id"])


def games(sbl, competition_id: int, season_id: int) -> pd.DataFrame:
    """Return the games frame for a comp-season (has home_team_id / away_team_id)."""
    return sbl.games(competition_id, season_id)


def events(
    sbl,
    game_id: int,
    *,
    cache_dir: Path = cache.DEFAULT_CACHE_DIR,
    use_cache: bool = True,
) -> pd.DataFrame:
    """Return one game's events, content-addressed-cached per game."""
    key = cache.content_key(STATSBOMB, "events", game_id, LOADER_VERSION)
    if use_cache:
        cached = cache.load(key, cache_dir)
        if cached is not None:
            return cached
    df = sbl.events(game_id)
    if use_cache:
        cache.store(df, key, cache_dir)
    return df
