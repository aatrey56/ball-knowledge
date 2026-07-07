"""Integration smoke: real StatsBomb pull -> SPADL. Network + heavy; excluded from CI.

Run locally with:  .venv/bin/pytest -m integration -s
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration

SMOKE_N_GAMES = 8


def test_laliga_1516_ingest_to_spadl(capsys) -> None:
    import pandas as pd

    from ball_knowledge.schemas import SPADL_REQUIRED_COLUMNS
    from ball_knowledge.sources import statsbomb as sb
    from ball_knowledge.spadl_convert import game_to_actions

    sbl = sb.loader()
    cid, sid = sb.resolve_comp_season(sbl.competitions(), "La Liga", "2015/2016")
    assert (cid, sid) == (11, 27)

    games = sb.games(sbl, cid, sid)
    assert len(games) >= 300, "expected the full 380-match season"

    frames, players = [], set()
    for _, game in games.head(SMOKE_N_GAMES).iterrows():
        raw = sb.events(sbl, int(game["game_id"]))
        actions = game_to_actions(raw, int(game["home_team_id"]))
        assert set(actions.columns) >= SPADL_REQUIRED_COLUMNS
        frames.append(actions)
        players.update(raw["player_id"].dropna().unique())

    all_actions = pd.concat(frames, ignore_index=True)
    assert len(all_actions) > 3000
    with capsys.disabled():
        print(
            f"\nSMOKE ok: {SMOKE_N_GAMES} games -> {len(all_actions):,} SPADL actions, "
            f"{all_actions.columns.size} cols, {len(players)} distinct players"
        )
