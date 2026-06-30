# github-stats-etl

A small daily ETL pipeline: pulls repo metadata from the GitHub API for one or more usernames, cleans it with pandas, and loads it into Postgres as a dated snapshot. Run it daily and you get a time series of star growth, language mix, and repo age — not just a single point-in-time read.

## Pipeline

```
extract.py   →  GitHub REST API, paginated, optional token for higher rate limits
transform.py →  raw JSON → pandas DataFrame → drop forks → compute repo age → language breakdown
load.py      →  upsert into Postgres, keyed on (full_name, snapshot_date)
scheduler.py →  runs once immediately, then daily at a configured UTC hour
```

Running the pipeline twice on the same day updates that day's row instead of creating a duplicate — `ON CONFLICT (full_name, snapshot_date) DO UPDATE`. Running it on a new day adds a new row, which is what actually builds the history.

## Running it

```bash
docker compose up --build
```

Or locally without Docker:

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/etl
export GITHUB_USERNAMES=FikratDev
python -m etl.pipeline   # one-off run
python -m etl.scheduler  # runs once, then daily
```

Sample output — run against `torvalds` instead of my own account, since my repos are too new to show meaningful star growth and a wall of zeros doesn't demonstrate much:

```
       name language  stars  age_days
      linux        C 237925      5412
 AudioNoise        C   4394       172
     uemacs        C   2065      3085
GuitarPedal        C   2052       286
   test-tlb        C   1025      3384
      1590A OpenSCAD    568       486
 pesconvert        C    566      3129
ScrollWheel        C    351        27

language  repo_count  total_stars
       C           8       248727
OpenSCAD           1          568
```

Forks are already excluded — `linux` itself is the only one of these that isn't a small side project, which is exactly the kind of signal `language_breakdown` is meant to surface.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```

`test_transform.py` covers the pandas logic with fixed sample data — no network calls. `test_load.py` runs the upsert logic against an in-memory SQLite database rather than a real Postgres instance; the `ON CONFLICT DO UPDATE` syntax used in `load.py` works identically on both, so the tests exercise the real SQL path without needing Docker just to run `pytest`.

## Design notes

- **Why upsert on (full_name, snapshot_date) instead of just appending**: re-runs happen — a scheduler retry, a manual debug run, a deploy that restarts mid-job. Without the composite key, every accidental re-run duplicates that day's data and silently corrupts the time series.
- **Why exclude forks**: a fork's star count belongs to the upstream repo, not to the work done on the fork. Including them would inflate "my" stats with numbers that aren't really mine.
- **Why pandas for a pipeline this small**: honestly, a simple loop would work fine here too. Pandas earns its place once you want grouped aggregations (`language_breakdown`) without hand-rolling them — and it's the standard tool for this kind of work, so using it idiomatically is part of the point.

## Stack

Python 3.12 · httpx · pandas · SQLAlchemy · PostgreSQL · APScheduler · Docker Compose
