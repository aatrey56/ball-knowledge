"""SPADL conversion — StatsBomb events -> SPADL actions.

Minimal for the Phase-1 smoke test: one game's events -> valuation-agnostic SPADL
actions via socceraction, validated against the SPADL column contract. xT/VAEP
valuation is Phase 3. The socceraction import is lazy (see ``sources/statsbomb.py``).
"""

from __future__ import annotations

import pandas as pd

from ball_knowledge.schemas import SPADL_REQUIRED_COLUMNS, require_columns


def game_to_actions(events: pd.DataFrame, home_team_id: int) -> pd.DataFrame:
    """Convert one game's StatsBomb events to SPADL actions."""
    from socceraction.spadl.statsbomb import convert_to_actions

    actions = convert_to_actions(events, home_team_id)
    require_columns(actions, SPADL_REQUIRED_COLUMNS, frame_name="SPADL actions")
    return actions
