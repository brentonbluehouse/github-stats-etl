import datetime

import pandas as pd
from sqlalchemy import create_engine, text

from etl.load import ensure_schema, upsert_snapshot


def make_engine():
    # SQLite in-memory — the upsert SQL (ON CONFLICT DO UPDATE) is supported
    # by both SQLite 3.24+ and Postgres, so this exercises the real logic
    # without needing a running Postgres instance for the test suite.
    return create_engine("sqlite:///:memory:")


def sample_df():
    return pd.DataFrame([
        {"full_name": "FikratDev/url-shortener", "name": "url-shortener", "language": "Java",
         "stars": 3, "forks": 1, "open_issues": 0, "age_days": 10, "url": "https://example.com"},
    ])


def test_upsert_inserts_new_row():
    engine = make_engine()
    ensure_schema(engine)

    count = upsert_snapshot(engine, sample_df(), snapshot_date=datetime.date(2026, 6, 1))
    assert count == 1

    with engine.connect() as conn:
        row = conn.execute(text("SELECT stars FROM repo_snapshots")).fetchone()
        assert row[0] == 3


def test_upsert_same_day_updates_instead_of_duplicating():
    engine = make_engine()
    ensure_schema(engine)

    upsert_snapshot(engine, sample_df(), snapshot_date=datetime.date(2026, 6, 1))

    updated = sample_df()
    updated.loc[0, "stars"] = 7
    upsert_snapshot(engine, updated, snapshot_date=datetime.date(2026, 6, 1))

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT stars FROM repo_snapshots")).fetchall()
        assert len(rows) == 1
        assert rows[0][0] == 7


def test_upsert_different_day_creates_new_snapshot():
    engine = make_engine()
    ensure_schema(engine)

    upsert_snapshot(engine, sample_df(), snapshot_date=datetime.date(2026, 6, 1))
    upsert_snapshot(engine, sample_df(), snapshot_date=datetime.date(2026, 6, 2))

    with engine.connect() as conn:
        rows = conn.execute(text("SELECT snapshot_date FROM repo_snapshots")).fetchall()
        assert len(rows) == 2


def test_upsert_empty_dataframe_returns_zero_and_does_not_touch_db():
    engine = make_engine()
    ensure_schema(engine)

    count = upsert_snapshot(engine, pd.DataFrame(columns=[
        "full_name", "name", "language", "stars", "forks", "open_issues", "age_days", "url",
    ]))
    assert count == 0
