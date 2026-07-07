# Ball-Knowledge

A football **event-data bank** and player-fingerprinting pipeline.

Ingests raw event data from **StatsBomb** (`statsbombpy`) and **Wyscout**
(figshare, via `kloppy`), converts everything through **socceraction → SPADL**,
and values every on-ball action with **VAEP** (offensive/defensive action value)
and **xT** (expected threat). The output is one tidy **player-comp-season
attribute table**: totals, per-90 rates, and — the core deliverable —
**position-normalized percentiles** that turn raw output into a comparable
"fingerprint" of how a player performs *relative to peers in the same role*.

## Why this exists

Raw event counts don't compare across roles or eras. A centre-back with 3000
passes and a striker with 40 shots can't be ranked on the same axis. Ball-Knowledge
normalizes **within source, within season, within position bucket** so each player
gets a percentile fingerprint against their true peer group — the basis for talent
identification, stylistic comparison, and (with the ordinal `hand_tier` and the
non-circular `structural_elite` label) supervised experiments.

## Pipeline

```
StatsBomb (statsbombpy) ─┐
                         ├─► socceraction ─► SPADL ─► VAEP + xT ─► per-player-comp-season
Wyscout (kloppy/figshare)┘        (content-addressed parquet cache, pydantic-validated handoffs)
                                                     │
                                          normalize (pct_ss, pct_ssp, z_ssp)
                                                     │
                                          label (hand_tier, structural_elite)
                                                     │
                                    player_seasons_events.parquet + DuckDB view
```

See [`docs/EVENT_INGEST_SPEC.md`](docs/EVENT_INGEST_SPEC.md) — the contract.

## Setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Status

Bootstrapping. First milestone: build + validate on **La Liga 2015/16 only**
(schema, all-players coverage, both percentile columns, both labels, sane position
buckets), then run the full comp-season set.
