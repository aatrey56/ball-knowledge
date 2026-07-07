"""Unit tests for ingest primitives — no network, no socceraction. CI-safe."""

from __future__ import annotations

import pandas as pd
import pytest
from pydantic import ValidationError

from ball_knowledge import cache
from ball_knowledge.schemas import (
    SPADL_REQUIRED_COLUMNS,
    RawEventsManifest,
    require_columns,
)
from ball_knowledge.sources import statsbomb as sb


def _fake_competitions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "competition_id": [11, 43],
            "season_id": [27, 3],
            "competition_name": ["La Liga", "FIFA World Cup"],
            "season_name": ["2015/2016", "2018"],
        }
    )


def test_resolve_comp_season_case_insensitive() -> None:
    assert sb.resolve_comp_season(_fake_competitions(), "la LIGA", "2015/2016") == (11, 27)


def test_resolve_comp_season_missing_raises() -> None:
    with pytest.raises(LookupError):
        sb.resolve_comp_season(_fake_competitions(), "Serie A", "2015/2016")


def test_content_key_deterministic_and_distinct() -> None:
    assert cache.content_key("statsbomb", "events", 1) == cache.content_key(
        "statsbomb", "events", 1
    )
    assert cache.content_key("statsbomb", "events", 1) != cache.content_key(
        "statsbomb", "events", 2
    )


def test_cache_round_trip(tmp_path) -> None:
    df = pd.DataFrame({"a": [1, 2, 3]})
    key = cache.content_key("t", 1)
    assert cache.load(key, tmp_path) is None
    cache.store(df, key, tmp_path)
    pd.testing.assert_frame_equal(cache.load(key, tmp_path), df)


def test_events_hits_cache_without_calling_loader(tmp_path) -> None:
    key = cache.content_key(sb.STATSBOMB, "events", 999, sb.LOADER_VERSION)
    cache.store(pd.DataFrame({"x": [1]}), key, tmp_path)

    class BoomLoader:
        def events(self, game_id):  # must NOT be called on a cache hit
            raise AssertionError("network hit despite cache")

    out = sb.events(BoomLoader(), 999, cache_dir=tmp_path)
    assert list(out["x"]) == [1]


def test_require_columns() -> None:
    ok = pd.DataFrame(columns=list(SPADL_REQUIRED_COLUMNS))
    require_columns(ok, SPADL_REQUIRED_COLUMNS, frame_name="ok")
    with pytest.raises(ValueError, match="missing columns"):
        require_columns(pd.DataFrame({"game_id": []}), SPADL_REQUIRED_COLUMNS, frame_name="bad")


def test_manifest_rejects_empty_pull() -> None:
    with pytest.raises(ValidationError):
        RawEventsManifest(
            source="statsbomb",
            competition_id=11,
            season_id=27,
            n_games=0,
            n_events=0,
            n_players=0,
            columns=[],
        )
