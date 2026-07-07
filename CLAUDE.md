# CLAUDE.md — Ball-Knowledge

A football **event-data bank**: StatsBomb + Wyscout → socceraction → SPADL →
VAEP + xT → a position-normalized player-comp-season fingerprint table.
This is a solo AI/ML + data-engineering **portfolio** project. Optimize for
correct, well-reasoned, well-documented data science — not shipping speed.

## The contract

`docs/EVENT_INGEST_SPEC.md` is the source of truth for sources, schema,
normalization, labels, and minutes handling. Follow it exactly; update it when
a decision changes.

## Non-negotiables

1. **Never pool StatsBomb and Wyscout into one distribution.** They are different
   data-generating processes (different event taxonomies, annotators, definitions).
   Normalize *within* source; compare percentiles *across* sources. The `source`
   column is part of the key, not metadata.
2. **Percentiles are computed within `(source, season, position_bucket)`** for the
   primary fingerprint (`pct_ssp` / `z_ssp`), and within `(source, season)` for the
   role-agnostic view (`pct_ss`). A striker is ranked against strikers, not keepers.
3. **`structural_elite` must stay non-circular** — derived only from minutes + team
   success (points/round reached from match results), never from any player event
   stat. It is an *independent* label, not a repackaging of the features.
4. **`hand_tier` is static per player** across all their seasons. Name-match
   carefully across sources (StatsBomb full legal names vs Wyscout short names).
5. **Validation at every handoff** via pydantic. A bad cell coerces-or-nulls; the
   run does not crash on one row.
6. **Content-addressed cache** for raw pulls under `data/cache/` (gitignored) so
   re-runs don't re-fetch.

## Build discipline (token + correctness)

- **Build and TEST on La Liga 2015/16 ONLY first.** Confirm: schema is right, ALL
  players appear (not a filtered list), both percentile columns populate, both
  labels populate, position buckets look sane. **Then STOP and hand back** before
  the full multi-comp pull.
- Any mechanical fetch/parse **subagent** must set `model: claude-haiku-4-5`.
  No orchestration subagents.
- Explain the **stats reasoning** inline as you build (why within-position
  percentiles, why the two sources stay separate, what VAEP vs xT each capture).
  The owner is learning the DS depth, not just collecting output.

## Environment

Isolated venv at `.venv` (Python 3.12). Install with
`.venv/bin/python -m pip install -r requirements.txt`. Do not install into the
system framework Python.

## Layout

```
ball_knowledge/
  config.py        # comp-season registry, position-bucket maps, hand_tier list, thresholds
  sources/         # statsbomb.py (statsbombpy), wyscout.py (kloppy/figshare)
  cache.py         # content-addressed parquet cache for raw pulls
  schemas.py       # pydantic models validated at each handoff
  spadl_convert.py # socceraction event -> SPADL actions
  metrics.py       # VAEP, xT, and the full socceraction metric set (totals + per-90)
  positions.py     # detailed position -> bucket by modal minutes; multi_position flag
  normalize.py     # pct_ss, pct_ssp, z_ssp (within source)
  labels.py        # hand_tier, structural_elite (non-circular)
  build.py         # orchestration -> player_seasons_events.parquet + DuckDB view
docs/EVENT_INGEST_SPEC.md
tests/
data/              # gitignored: cache/ (raw) + derived/ (final table + .duckdb)
```
