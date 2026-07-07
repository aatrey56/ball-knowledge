"""Validation guards applied at each pipeline handoff.

Pydantic validates the small *manifests* (what was pulled). Large event/action
frames are validated with a fast column contract (``require_columns``) rather than
per-row models, which would be prohibitively slow over ~600k actions.
"""

from __future__ import annotations

import pandas as pd
from pydantic import BaseModel, Field


class CompSeasonRef(BaseModel):
    """A resolved (source, competition, season) with its numeric ids."""

    source: str
    competition: str
    season: str
    competition_id: int
    season_id: int


class RawEventsManifest(BaseModel):
    """Summary contract for a raw events pull — asserts a non-empty, sane result."""

    source: str
    competition_id: int
    season_id: int
    n_games: int = Field(ge=1)
    n_events: int = Field(ge=1)
    n_players: int = Field(ge=1)
    columns: list[str]


# Core SPADL action columns socceraction guarantees post-conversion.
SPADL_REQUIRED_COLUMNS: frozenset[str] = frozenset(
    {
        "game_id",
        "period_id",
        "time_seconds",
        "team_id",
        "player_id",
        "start_x",
        "start_y",
        "end_x",
        "end_y",
        "type_id",
        "result_id",
        "bodypart_id",
    }
)


def require_columns(df: pd.DataFrame, required: frozenset[str], *, frame_name: str) -> None:
    """Raise ``ValueError`` if ``df`` is missing any of ``required`` columns."""
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{frame_name} is missing columns: {sorted(missing)}")
