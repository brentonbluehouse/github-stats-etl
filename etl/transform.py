"""
Turns raw GitHub API repo JSON into a clean, analysis-ready DataFrame.

Pure functions, no I/O — easy to test without a network connection.
"""

from datetime import datetime, timezone

import pandas as pd

COLUMNS = [
    "name", "full_name", "language", "stars", "forks",
    "open_issues", "is_fork", "created_at", "pushed_at", "url",
]


def to_dataframe(repos: list[dict]) -> pd.DataFrame:
    if not repos:
        return pd.DataFrame(columns=COLUMNS)

    df = pd.DataFrame([
        {
            "name": r["name"],
            "full_name": r["full_name"],
            "language": r.get("language") or "unknown",
            "stars": r["stargazers_count"],
            "forks": r["forks_count"],
            "open_issues": r["open_issues_count"],
            "is_fork": r["fork"],
            "created_at": r["created_at"],
            "pushed_at": r["pushed_at"],
            "url": r["html_url"],
        }
        for r in repos
    ])

    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["pushed_at"] = pd.to_datetime(df["pushed_at"], utc=True)
    return df


def exclude_forks(df: pd.DataFrame) -> pd.DataFrame:
    return df[~df["is_fork"]].reset_index(drop=True)


def add_age_days(df: pd.DataFrame, as_of: datetime | None = None) -> pd.DataFrame:
    as_of = as_of or datetime.now(timezone.utc)
    df = df.copy()
    df["age_days"] = (as_of - df["created_at"]).dt.days
    return df


def language_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Repo count and total stars per language, sorted by repo count."""
    return (
        df.groupby("language")
        .agg(repo_count=("name", "count"), total_stars=("stars", "sum"))
        .sort_values("repo_count", ascending=False)
        .reset_index()
    )
