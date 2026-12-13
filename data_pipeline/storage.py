"""Store pipeline data in a local DuckDB database."""

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path("data") / "pipeline.duckdb"


def get_connection(db_path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    """Open the database and create the tables if they do not exist yet."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw_observations (
            series_name VARCHAR NOT NULL,
            date        DATE NOT NULL,
            value       DOUBLE,
            fetched_at  TIMESTAMP NOT NULL,
            PRIMARY KEY (series_name, date)
        )
    """)
    return con


def save_raw(con: duckdb.DuckDBPyConnection, df: pd.DataFrame, series_name: str) -> int:
    """Insert new observations and update existing ones. Returns the number of rows written.

    Rows without a value are skipped: EVDS returns empty rows for dates before a
    series starts and for public holidays.
    """
    df = df.dropna(subset=[series_name])
    if df.empty:
        return 0

    incoming = pd.DataFrame({
        "series_name": series_name,
        "date": df["date"],
        "value": df[series_name],
        "fetched_at": pd.Timestamp.now(),
    })

    con.register("incoming", incoming)
    con.execute("""
        INSERT OR REPLACE INTO raw_observations
        SELECT
            series_name,
            CAST(date AS DATE),
            CASE WHEN isnan(value) THEN NULL ELSE value END,
            fetched_at
        FROM incoming
    """)
    con.unregister("incoming")
    return len(incoming)


def load_raw(con: duckdb.DuckDBPyConnection, series_name: str) -> pd.DataFrame:
    """Read one series from the database, ordered by date."""
    return con.execute(
        "SELECT date, value FROM raw_observations WHERE series_name = ? ORDER BY date",
        [series_name],
    ).df()

def last_date(con: duckdb.DuckDBPyConnection, series_name: str) -> date | None:
    """Return the most recent stored date of a series, or None if it is not stored yet."""
    return con.execute(
        "SELECT MAX(date) FROM raw_observations WHERE series_name = ?", [series_name]
    ).fetchall()[0][0]


def load_all_raw(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Read every stored observation in long format."""
    return con.execute(
        "SELECT series_name, date, value FROM raw_observations ORDER BY series_name, date"
    ).df()


def save_weekly(con: duckdb.DuckDBPyConnection, weekly: pd.DataFrame) -> None:
    """Replace the weekly modelling table with a freshly built one."""
    con.register("weekly_df", weekly.reset_index())
    con.execute("CREATE OR REPLACE TABLE weekly_market AS SELECT * FROM weekly_df")
    con.unregister("weekly_df")

if __name__ == "__main__":
    from data_pipeline.fetch import fetch_series
    from data_pipeline.series import SERIES

    name = "funding_cost"
    con = get_connection()

    df = fetch_series(SERIES[name], "01-01-2026", "13-12-2026", name)
    print("Written (first run): ", save_raw(con, df, name))
    print("Written (second run):", save_raw(con, df, name))

    count = con.execute(
        "SELECT COUNT(*) FROM raw_observations WHERE series_name = ?", [name]
    ).fetchone()[0]
    print("Rows in database:", count)

    stored = load_raw(con, name)
    print(stored.tail())
    print("Missing values:", stored["value"].isna().sum())
    con.close()