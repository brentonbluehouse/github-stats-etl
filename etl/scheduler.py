"""Runs the pipeline once immediately, then daily at the configured UTC hour."""

import logging
import os

from apscheduler.schedulers.blocking import BlockingScheduler

from etl.pipeline import run

log = logging.getLogger(__name__)


def job() -> None:
    usernames = os.environ.get("GITHUB_USERNAMES", "FikratDev").split(",")
    database_url = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/etl")
    token = os.environ.get("GITHUB_TOKEN")
    run(usernames, database_url, token)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    hour = int(os.environ.get("RUN_HOUR_UTC", "3"))

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(job, "cron", hour=hour, id="daily_snapshot")

    log.info("Running initial snapshot before entering the daily schedule")
    job()

    log.info("Scheduled to run daily at %02d:00 UTC", hour)
    scheduler.start()


if __name__ == "__main__":
    main()
