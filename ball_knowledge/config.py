"""Static registries and thresholds for the Ball-Knowledge ingest.

Everything here is a *decision*, not derived data: which comp-seasons to pull,
how detailed positions collapse into buckets, the hand-labelled tier list, and the
minutes thresholds. IDs are deliberately NOT hardcoded — they are resolved at
runtime from the source's own competition index (see docs/EVENT_INGEST_SPEC.md §1).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 1. Comp-season registry — pull ALL players in each. Names, not numeric IDs.
#    `source` is part of the primary key; distributions never pool across sources.
# ---------------------------------------------------------------------------
STATSBOMB = "statsbomb"
WYSCOUT = "wyscout"

# Each entry: (source, competition, season). `competition`/`season` are matched
# (case-insensitively) against the source's own competition index at load time.
COMP_SEASONS: list[dict[str, str]] = [
    # --- StatsBomb open data (Barça-centric La Liga + tournaments + finals) ---
    {"source": STATSBOMB, "competition": "La Liga", "season": "2015/2016"},
    {"source": STATSBOMB, "competition": "La Liga", "season": "2017/2018"},
    {"source": STATSBOMB, "competition": "FIFA World Cup", "season": "2018"},
    {"source": STATSBOMB, "competition": "UEFA Euro", "season": "2020"},
    {"source": STATSBOMB, "competition": "Copa America", "season": "2024"},
    {"source": STATSBOMB, "competition": "Champions League", "season": "finals"},
    {"source": STATSBOMB, "competition": "Ligue 1", "season": "2021/2022"},  # Messi-PSG
    # --- Wyscout (Pappalardo figshare public set) ---
    {"source": WYSCOUT, "competition": "European Championship", "season": "2016"},
    {"source": WYSCOUT, "competition": "World Cup", "season": "2018"},
    {"source": WYSCOUT, "competition": "French Ligue 1", "season": "2017/2018"},
]
# NOTE: exact competition/season *names* differ per source and per statsbombpy
# version; the loader resolves them against the live index and logs any miss,
# rather than trusting these strings blindly. This registry is the intent.

# ---------------------------------------------------------------------------
# 2. Position buckets: GK CB FB DM CM AM W ST
#    Detailed role -> bucket. Assigned per player-season by MODAL minutes.
# ---------------------------------------------------------------------------
POSITION_BUCKETS = ("GK", "CB", "FB", "DM", "CM", "AM", "W", "ST")

# StatsBomb `position.name` -> bucket
STATSBOMB_POSITION_MAP: dict[str, str] = {
    "Goalkeeper": "GK",
    "Center Back": "CB",
    "Left Center Back": "CB",
    "Right Center Back": "CB",
    "Right Back": "FB",
    "Left Back": "FB",
    "Right Wing Back": "FB",
    "Left Wing Back": "FB",
    "Center Defensive Midfield": "DM",
    "Left Defensive Midfield": "DM",
    "Right Defensive Midfield": "DM",
    "Center Midfield": "CM",
    "Left Center Midfield": "CM",
    "Right Center Midfield": "CM",
    "Center Attacking Midfield": "AM",
    "Left Attacking Midfield": "AM",
    "Right Attacking Midfield": "AM",
    "Secondary Striker": "AM",  # judgment call: second playmaker, revisit if needed
    "Left Wing": "W",
    "Right Wing": "W",
    "Left Midfield": "W",  # wide midfielder in a flat 4 — treated as wide/W
    "Right Midfield": "W",
    "Center Forward": "ST",
    "Left Center Forward": "ST",
    "Right Center Forward": "ST",
}

# Wyscout role codes -> bucket (kloppy exposes Wyscout position codes).
# Refined when Wyscout is actually loaded; StatsBomb is the test source first.
WYSCOUT_POSITION_MAP: dict[str, str] = {
    "GK": "GK",
    "CB": "CB",
    "LCB": "CB",
    "RCB": "CB",
    "LCB3": "CB",
    "RCB3": "CB",
    "RB": "FB",
    "LB": "FB",
    "RWB": "FB",
    "LWB": "FB",
    "RB5": "FB",
    "LB5": "FB",
    "DMF": "DM",
    "LDMF": "DM",
    "RDMF": "DM",
    "LCMF": "CM",
    "RCMF": "CM",
    "LCMF3": "CM",
    "RCMF3": "CM",
    "AMF": "AM",
    "LAMF": "AM",
    "RAMF": "AM",
    "RW": "W",
    "LW": "W",
    "RWF": "W",
    "LWF": "W",
    "RMF": "W",
    "LMF": "W",
    "SS": "AM",
    "CF": "ST",
}

# Second bucket counts as a genuine secondary role above this share of minutes.
MULTI_POSITION_THRESHOLD = 0.30

# ---------------------------------------------------------------------------
# 3. hand_tier — ordinal, STATIC per player across all seasons.
#    Aliases handle cross-source name formats (StatsBomb legal names vs Wyscout
#    short names). Matching is done on normalized aliases in labels.py.
# ---------------------------------------------------------------------------
# tier -> list of (canonical, [aliases]) for name-matching across sources.
HAND_TIER: dict[int, list[dict[str, object]]] = {
    4: [
        {
            "canonical": "Lionel Messi",
            "aliases": [
                "Lionel Andrés Messi Cuccittini",
                "Lionel Andres Messi",
                "L. Messi",
                "Leo Messi",
            ],
        },
        {
            "canonical": "Cristiano Ronaldo",
            "aliases": [
                "Cristiano Ronaldo dos Santos Aveiro",
                "C. Ronaldo",
                "Cristiano Ronaldo Aveiro",
            ],
        },
    ],
    3: [
        {
            "canonical": "Neymar",
            "aliases": [
                "Neymar da Silva Santos Júnior",
                "Neymar Jr",
                "Neymar Junior",
                "Neymar da Silva Santos Junior",
            ],
        },
        {
            "canonical": "Kylian Mbappé",
            "aliases": ["Kylian Mbappe", "Kylian Mbappé Lottin", "K. Mbappé", "K. Mbappe"],
        },
    ],
    2: [
        {"canonical": "Sergio Busquets", "aliases": ["Sergio Busquets Burgos", "S. Busquets"]},
        {
            "canonical": "Andrés Iniesta",
            "aliases": ["Andres Iniesta", "Andrés Iniesta Luján", "A. Iniesta"],
        },
        {
            "canonical": "Xavi",
            "aliases": [
                "Xavier Hernández Creus",
                "Xavier Hernandez",
                "Xavi Hernández",
                "X. Hernández",
            ],
        },
        {"canonical": "Kevin De Bruyne", "aliases": ["Kevin De Bruyne", "K. De Bruyne"]},
    ],
    1: [
        {"canonical": "Mesut Özil", "aliases": ["Mesut Ozil", "Mesut Özil", "M. Özil", "M. Ozil"]},
        {"canonical": "Gareth Bale", "aliases": ["Gareth Frank Bale", "G. Bale"]},
    ],
}
DEFAULT_HAND_TIER = 0

# ---------------------------------------------------------------------------
# 4. Minutes handling & structural_elite thresholds
# ---------------------------------------------------------------------------
DOMESTIC_MINUTES_FLOOR = 720  # min to appear in a domestic-league row
TOURNAMENT_LOW_N_MINUTES = 270  # below this a tournament row is low_n=True
STRUCTURAL_ELITE_MINUTES = 1800  # league / Barça-slice minutes bar
STRUCTURAL_ELITE_TOP_N = 6  # "top-6 team by points"
STRUCTURAL_ELITE_TOURNAMENT_MINUTES = 270  # tournament minutes bar (with QF+)

# Competitions treated as knockout tournaments (min bar 270 + QF-reached rule)
# rather than domestic leagues (min bar 720). Matched loosely by name.
TOURNAMENT_COMPETITIONS = {
    "fifa world cup",
    "world cup",
    "uefa euro",
    "european championship",
    "copa america",
    "champions league",
}

# Barça-slice fallback. IMPORTANT empirical finding (2026-07-06): StatsBomb open
# La Liga *2015/16* is the FULL 380-match season, so top-6-by-points standings are
# computable directly and the top-6 rule applies. Other open La Liga seasons (the
# Messi collection, e.g. 2017/18+) are Barça-matches-only subsets — for those,
# fall back to gating on Barcelona minutes. structural_elite detects coverage
# (full round-robin vs partial) and picks the right rule per comp-season.
BARCA_SLICE_TEAM = "Barcelona"
