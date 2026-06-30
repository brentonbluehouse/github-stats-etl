"""Orchestrates extract -> transform -> load for one or more GitHub usernames."""

import logging
import os

from etl.extract import fetch_repos
from etl.load import ensure_schema, get_engine, upsert_snapshot
from etl.transform import add_age_days, exclude_forks, to_dataframe

log = logging.getLogger(__name__)


def run(usernames: list[str], database_url: str, github_token: str | None = None) -> dict[str, int]:
    engine = get_engine(database_url)
    ensure_schema(engine)

    results: dict[str, int] = {}
    for username in usernames:
        log.info("Fetching repos for %s", username)
        raw = fetch_repos(username, token=github_token)

        df = to_dataframe(raw)
        df = exclude_forks(df)
        df = add_age_days(df)

        row_count = upsert_snapshot(engine, df)
        results[username] = row_count
        log.info("Loaded %d repo snapshot(s) for %s", row_count, username)

    return results


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    usernames = os.environ.get("GITHUB_USERNAMES", "FikratDev").split(",")
    database_url = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/etl")
    token = os.environ.get("GITHUB_TOKEN")

    run(usernames, database_url, token)


if __name__ == "__main__":
    main()
