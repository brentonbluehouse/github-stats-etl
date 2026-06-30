"""
Loads the transformed snapshot into Postgres.

Upserts on (full_name, snapshot_date) so re-running the pipeline for the
same day is idempotent, and running it daily builds a historical time
series instead of overwriting the previous day's numbers.
"""

from datetime import date

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

SCHEMA = """
CREATE TABLE IF NOT EXISTS repo_snapshots (
    full_name TEXT NOT NULL,
    snapshot_date DATE NOT NULL,
    name TEXT NOT NULL,
    language TEXT,
    stars INTEGER NOT NULL,
    forks INTEGER NOT NULL,
    open_issues INTEGER NOT NULL,
    age_days INTEGER NOT NULL,
    url TEXT,
    PRIMARY KEY (full_name, snapshot_date)
);
"""

UPSERT_SQL = text("""
    INSERT INTO repo_snapshots
        (full_name, snapshot_date, name, language, stars, forks, open_issues, age_days, url)
    VALUES
        (:full_name, :snapshot_date, :name, :language, :stars, :forks, :open_issues, :age_days, :url)
    ON CONFLICT (full_name, snapshot_date) DO UPDATE SET
        stars = excluded.stars,
        forks = excluded.forks,
        open_issues = excluded.open_issues,
        age_days = excluded.age_days
""")


def get_engine(database_url: str) -> Engine:
    return create_engine(database_url)


def ensure_schema(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text(SCHEMA))


def upsert_snapshot(engine: Engine, df: pd.DataFrame, snapshot_date: date | None = None) -> int:
    snapshot_date = snapshot_date or date.today()

    if df.empty:
        return 0

    rows = df.assign(snapshot_date=snapshot_date)[
        ["full_name", "snapshot_date", "name", "language", "stars", "forks", "open_issues", "age_days", "url"]
    ].to_dict(orient="records")

    with engine.begin() as conn:
        for row in rows:
            conn.execute(UPSERT_SQL, row)

    return len(rows)
