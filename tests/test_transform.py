from datetime import datetime, timezone

from etl.transform import add_age_days, exclude_forks, language_breakdown, to_dataframe

SAMPLE_REPOS = [
    {
        "name": "url-shortener", "full_name": "FikratDev/url-shortener",
        "language": "Java", "stargazers_count": 3, "forks_count": 1,
        "open_issues_count": 0, "fork": False,
        "created_at": "2026-05-01T00:00:00Z", "pushed_at": "2026-05-20T00:00:00Z",
        "html_url": "https://github.com/FikratDev/url-shortener",
    },
    {
        "name": "some-fork", "full_name": "FikratDev/some-fork",
        "language": "Python", "stargazers_count": 0, "forks_count": 0,
        "open_issues_count": 2, "fork": True,
        "created_at": "2026-04-01T00:00:00Z", "pushed_at": "2026-04-02T00:00:00Z",
        "html_url": "https://github.com/FikratDev/some-fork",
    },
]


def test_to_dataframe_extracts_expected_columns():
    df = to_dataframe(SAMPLE_REPOS)
    assert len(df) == 2
    assert df.loc[0, "name"] == "url-shortener"
    assert df.loc[0, "stars"] == 3


def test_to_dataframe_handles_missing_language():
    repos = [{**SAMPLE_REPOS[0], "language": None}]
    df = to_dataframe(repos)
    assert df.loc[0, "language"] == "unknown"


def test_to_dataframe_empty_input_returns_empty_frame_with_columns():
    df = to_dataframe([])
    assert len(df) == 0
    assert "stars" in df.columns


def test_exclude_forks_drops_forked_repos():
    df = to_dataframe(SAMPLE_REPOS)
    filtered = exclude_forks(df)
    assert len(filtered) == 1
    assert filtered.iloc[0]["name"] == "url-shortener"


def test_add_age_days_computes_correct_age():
    df = to_dataframe([SAMPLE_REPOS[0]])
    as_of = datetime(2026, 5, 11, tzinfo=timezone.utc)
    df = add_age_days(df, as_of=as_of)
    assert df.loc[0, "age_days"] == 10


def test_language_breakdown_groups_and_sums_correctly():
    df = to_dataframe(SAMPLE_REPOS)
    breakdown = language_breakdown(df)
    java_row = breakdown[breakdown["language"] == "Java"].iloc[0]
    assert java_row["repo_count"] == 1
    assert java_row["total_stars"] == 3
