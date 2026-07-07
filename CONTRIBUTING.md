# Contributing & Engineering Standards

This repo is built to production-hygiene standards even though it's solo — the point
is to *practice* clean software/ML engineering. These rules are enforced by branch
protection + CI, not by good intentions.

## 1. Branching model (trunk-based, protected main)

- **`main` is protected and always green.** No one — human or AI — commits to it
  directly. The only direct commit to `main` is the repo's genesis baseline.
- All work happens on **short-lived branches off `main`**, merged via **Pull Request**.
- **Branch naming:** `<type>/<short-kebab-topic>` where `<type>` ∈
  `feat` · `fix` · `refactor` · `chore` · `test` · `docs` · `perf`.
  Examples: `feat/statsbomb-ingest`, `feat/vaep-benchmark`, `fix/spadl-carry-dedup`.

## 2. Commits

- **Conventional Commits:** `feat: …`, `fix: …`, `refactor: …`, `chore: …`,
  `test: …`, `docs: …`, `perf: …`.
- One logical change per commit; present-tense, imperative subject.

## 3. Pull Requests (the only path into `main`)

A PR may merge only when **all** of these hold:
1. **CI is green** — `ruff` (lint) + `mypy` (types) + `pytest -m "not integration"` all pass.
2. It's **scoped and reviewable** — one phase/concern per PR, small diffs preferred.
3. The description states **what / why / how tested**.
4. Branch is up to date with `main` (rebase, don't merge-commit noise).

## 4. Code standards

- **Respect the pipeline layers** (see `docs/EVENT_INGEST_SPEC.md`):
  `ingest → SPADL → value(xT/VAEP) → aggregate → normalize → label → assemble`.
  A module owns one layer; don't reach across (e.g. no normalization inside the loader).
- **Validate at every handoff** with pydantic (`schemas.py`); a bad row coerces-or-nulls,
  never crashes the run.
- **Config-driven, no magic numbers** — comp-seasons, position maps, `hand_tier`, and
  minutes thresholds live in `ball_knowledge/config.py`, not scattered in code.
- **Determinism** — seed models; sort before serializing; same input → same output.
- **Type hints on public functions; docstrings on non-obvious logic** (esp. the stats).
- **Never pool StatsBomb and Wyscout distributions** — normalize within source.

## 5. Tests

- **Unit tests never hit the network or train models** — use small fixtures; they run in CI.
- Anything that pulls from StatsBomb/Wyscout or trains VAEP is marked
  `@pytest.mark.integration` and is **excluded from CI** (run locally on demand).
- New logic ships with at least one unit test + one edge-case test.

## 6. Data & secrets

- **Never commit `data/`** (raw pulls, derived tables) or any credential — `.gitignore`
  covers `data/`, `.venv`, parquet, and `.duckdb`. Raw pulls live in the
  content-addressed cache and rebuild from source.

## 7. AI collaboration practices

- The AI assistant works **exactly like a teammate**: branch → PR → CI-green → review;
  **never edits `main` directly**, never force-merges.
- It **explains the reasoning** (especially the DS choices) and keeps diffs small and
  reviewable rather than dumping large rewrites.
- It **does not claim done without verifying** — it runs the quality gate and shows the
  output before proposing a merge, and reports failures honestly.

## 8. Local dev

```bash
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/pre-commit install          # ruff lint+format on every commit
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy ball_knowledge
.venv/bin/pytest -m "not integration"
```
