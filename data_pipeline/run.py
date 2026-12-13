"""Run the whole data pipeline with one command: fetch, store, transform."""

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

from data_pipeline import storage, transform
from data_pipeline.fetch import DATE_FORMAT, fetch_series
from data_pipeline.series import SERIES

HISTORY_START = date(2002, 1, 1)
REFRESH_DAYS = 90  # Download recent data again so EVDS revisions are picked up.

logger = logging.getLogger("pipeline")


def choose_start_date(last_stored: date | None, today: date, full: bool) -> date:
    """Decide where to start downloading a series.

    A full refresh (or a series not stored yet) downloads the whole history.
    Otherwise only the last REFRESH_DAYS days are downloaded again.
    """
    if full or last_stored is None:
        return HISTORY_START
    return max(HISTORY_START, min(last_stored, today) - timedelta(days=REFRESH_DAYS))


def update_raw(con, today: date, full: bool) -> list[str]:
    """Download every series into the database. Returns the names that failed."""
    failed = []
    for name, code in SERIES.items():
        start = choose_start_date(storage.last_date(con, name), today, full)
        try:
            df = fetch_series(
                code, start.strftime(DATE_FORMAT), today.strftime(DATE_FORMAT), name
            )
            written = storage.save_raw(con, df, name)
            logger.info("%-22s %5d rows written (from %s)", name, written, start)
        except Exception:
            logger.exception("Could not update %s", name)
            failed.append(name)
    return failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Update the deposit pricing data pipeline.")
    parser.add_argument("--full", action="store_true", help="download the whole history again")
    parser.add_argument("--export", type=Path, help="also write the weekly table to this CSV file")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    today = date.today()

    con = storage.get_connection()
    try:
        failed = update_raw(con, today, args.full)
        raw = storage.load_all_raw(con)
        weekly = transform.build_weekly_table(raw, transform.load_policy_rates())
        storage.save_weekly(con, weekly)
    finally:
        con.close()

    logger.info(
        "Weekly table: %d weeks, %s to %s",
        len(weekly), weekly.index.min().date(), weekly.index.max().date(),
    )
    print(weekly.tail(3).T.to_string(float_format=lambda x: f"{x:,.2f}"))

    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        weekly.to_csv(args.export, float_format="%.4f")
        logger.info("Weekly table exported to %s", args.export)

    if failed:
        logger.error("Failed series: %s", ", ".join(failed))
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())