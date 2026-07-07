# Event Ingest Spec — Ball-Knowledge (the contract)

Build the canonical **player-comp-season fingerprint table** from event data.
One row per `(player, competition, season, source)`. This document is the
contract: an implementer should be able to build the ingester from this alone.

## 0. Stats reasoning (read first — this is the point)

**Why VAEP *and* xT (they measure different things).**
- **xT (expected threat)** values *ball progression*. It puts a value on each
  pitch location (a 12×8 grid) equal to the probability that possession from there
  leads to a goal, learned via a Markov model. A move/carry/pass is worth
  `xT(end) − xT(start)`. It answers: *did this action move the ball to a more
  dangerous place?* It only credits actions that move the ball; it ignores
  defending, and it is possession-value, not shot-quality.
- **VAEP (Valuing Actions by Estimating Probabilities)** values *every* action —
  passes, dribbles, tackles, interceptions, shots — by how much it changes the
  team's probability of **scoring** *and* **conceding** in the near future
  (next ~10 actions). `VAEP = Δ P(score) − Δ P(concede)`, split into `vaep_off`
  and `vaep_def`. It answers: *did this action make my team more likely to score
  and less likely to concede?* It credits defensive work and penalizes turnovers,
  which xT cannot. VAEP requires **training two gradient-boosted classifiers**
  (score / concede) on labelled SPADL actions — it is a model, not a formula.
- Together: xT = progression lens; VAEP = full two-way action-value lens. Keeping
  both lets a fingerprint distinguish "great progressor" from "great all-round
  contributor," and surfaces defenders whom xT is blind to.

**Why normalize within `(source, season, position_bucket)`.**
Raw counts don't compare across roles: a CB accrues passes, a striker accrues
shots. Ranking them on one axis is meaningless. Percentile-within-position turns
each metric into "how does this player rank *among players who do the same job*"
— a role-fair fingerprint. We *also* keep a role-agnostic percentile
(`pct_ss`, within season only) to answer the different question "who was the best
player overall this season, ignoring position."

**Why StatsBomb and Wyscout distributions never merge.**
They are different data-generating processes: different event taxonomies,
annotation rules, and definitions of "pass" / "pressure" / "carry." Pooling them
into one distribution would compare annotation conventions, not players. So we
normalize *within* each source and only compare the resulting **percentiles**
across sources (percentiles are unit-free ranks, so a 90th-pct passer in StatsBomb
and a 90th-pct passer in Wyscout are comparable even if the raw pass counts aren't).
`source` is part of the primary key, never metadata.

## 1. Sources & comp-seasons

| Source | Loader | Comp-seasons |
|---|---|---|
| StatsBomb | `statsbombpy` (open data) | La Liga (Barça slice) 2015/16 & 2017/18, World Cup 2018, Euro 2020, Copa América 2024, UCL finals, Ligue 1 (relevant), Messi-PSG Ligue 1 |
| Wyscout | `kloppy` (Pappalardo figshare public set) | Big-5 leagues 2017/18, Euro 2016, World Cup 2018 |

Registry lives in `config.COMP_SEASONS` as `(source, competition, season)` **by
name**. IDs are resolved at runtime from `sb.competitions()` / the Wyscout file
index — never hardcode numeric IDs (they are an implementation detail and the
earlier FPL spec's lesson was "verify empirically, don't assume"). Some comps
(e.g. Euro 2016, Ligue 1 2017/18) exist only in Wyscout; that's expected and is
exactly why `source` is a key.

**Pull ALL players** in each comp-season, not a filtered list.

## 2. Pipeline & storage

```
load events (statsbombpy / kloppy)
  └─ content-addressed cache (data/cache/, hash of source+comp+season+loader-version)
  └─ pydantic validate raw event frame
convert to SPADL (socceraction.spadl)
  └─ pydantic validate SPADL frame
value actions:
  ├─ xT   (socceraction.xthreat — fit grid on the corpus, or load default)
  └─ VAEP (socceraction.vaep — features + labels + train xgboost score/concede, then value)
aggregate to player-comp-season (totals + per-90)
normalize (pct_ss, pct_ssp, z_ssp within source)
label (hand_tier, structural_elite)
write player_seasons_events.parquet + DuckDB view
```

- **Cache**: raw pulls are content-addressed parquet under `data/cache/`. Re-runs
  hit cache, never re-fetch. (VAEP note: ideally the score/concede model trains on
  a broad action corpus; when testing on a single comp-season it trains on that
  slice — document this and revisit when the full set is available.)
- **Validation**: a pydantic model guards each handoff (raw events → SPADL →
  valued actions → player-season row). A bad cell coerces-or-nulls; never crash on
  one row.

## 3. Schema — one row per `(player, competition, season, source)`

**Keys**: `player`, `season`, `competition`, `source`.

**Position**: `position_bucket` ∈ {GK, CB, FB, DM, CM, AM, W, ST}, assigned by
**modal minutes** that season (the bucket the player spent the most minutes in).
`multi_position = True` if the second bucket is > 30% of minutes.

**Volume**: `minutes`, `matches`.

**Metric set** (each as **total** and **per-90**):
`vaep_off, vaep_def, vaep_total, xt, xg, shots, xg_per_shot, passes, pass_pct,
progressive_passes, passes_final_third, passes_into_box, xa, carries,
progressive_carries, carries_into_box, take_ons, take_on_pct, progressive_distance,
pressures, interceptions, tackles, ball_recoveries, aerial_pct, touches_in_box`.
(Ratios like `pass_pct`, `take_on_pct`, `aerial_pct`, `xg_per_shot` are rates, not
counted per-90; per-90 applies to volume metrics.)

## 4. Normalization — the core (two percentile columns per metric)

All computed **within a single `source`** (never pooled across sources):
- **`pct_ss`** — percentile within `(source, season)` across **all** positions.
  "Best player overall that season, role-agnostic."
- **`pct_ssp`** — percentile within `(source, season, position_bucket)`.
  "Fingerprint vs same-role peers." **This is the primary lens.**
- **`z_ssp`** — z-score within `(source, season, position_bucket)` (standardized,
  for effect-size / modeling; percentiles are for reading).

Percentiles use per-90 (or ratio) values so volume-from-minutes doesn't dominate.

## 5. Labels (two)

- **`hand_tier`** (ordinal, static per player across all seasons):
  Messi / Ronaldo = **4**; Neymar / Mbappé = **3**;
  Busquets / Iniesta / Xavi / De Bruyne = **2**; Özil / Bale = **1**; else **0**.
  Match names carefully across sources (`config.HAND_TIER` holds aliases).
- **`structural_elite`** (boolean, **non-circular** — derived only from minutes +
  team success from match results, never from any player event stat):
  - Full league season → `minutes ≥ 1800` for a **top-6 team by points** (points
    computed from that season's match results).
  - Barça-only slice → `minutes ≥ 1800` for **Barcelona**.
  - Tournament → `minutes ≥ 270` **AND** the player's team reached **QF or better**.

## 6. Minutes handling

- **Domestic floor**: `minutes ≥ 720` to appear in the table.
- **Tournament rows**: kept even if short, but `low_n = True` when `minutes < 270`.
  `low_n` rows are **excluded from any effect-size calc** yet still shown in the
  fingerprint table.

## 7. Acceptance criteria (La Liga 2015/16 test slice — build this FIRST, then STOP)

1. Schema matches §3; `(player, competition, season, source)` is unique.
2. **ALL** La Liga 2015/16 players appear (coverage check vs raw event player list),
   not a filtered subset.
3. Both `pct_ss` and `pct_ssp` populate (non-null) for eligible rows.
4. Both labels populate: `hand_tier` (Messi/Suárez/Iniesta/Busquets get their tier;
   most players 0) and `structural_elite` (Barça ≥1800-min players True).
5. Position buckets look sane (Messi → W/AM/ST region, Piqué → CB, ter Stegen → GK).
6. Output `player_seasons_events.parquet` + a DuckDB view over it.

Then hand back before the full multi-comp pull.
