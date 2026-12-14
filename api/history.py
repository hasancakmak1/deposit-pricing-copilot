"""Log of the recommendations returned by the API, kept in a local DuckDB file."""

import json
from pathlib import Path

import duckdb

HISTORY_PATH = Path("data") / "recommendations.duckdb"


def _connect(db_path: Path) -> duckdb.DuckDBPyConnection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS recommendation_log (
            generated_at VARCHAR,
            week_end VARCHAR,
            package VARCHAR
        )
        """
    )
    return con


def save(package: dict, db_path: Path = HISTORY_PATH) -> None:
    """Add one recommendation package to the log."""
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO recommendation_log VALUES (?, ?, ?)",
            [package["generated_at"], package["week_end"], json.dumps(package)],
        )
    finally:
        con.close()


def load(limit: int = 10, db_path: Path = HISTORY_PATH) -> list[dict]:
    """The most recent packages, newest first."""
    con = _connect(db_path)
    try:
        rows = con.execute(
            "SELECT package FROM recommendation_log ORDER BY generated_at DESC, rowid DESC LIMIT ?",
            [limit],
        ).fetchall()
    finally:
        con.close()
    return [json.loads(row[0]) for row in rows]


def summarize(package: dict) -> dict:
    """Short version of a package: settings and the recommended rate per bucket."""
    recommendation = package["recommendation"]
    return {
        "generated_at": package["generated_at"],
        "week_end": package["week_end"],
        "settings": package["settings"],
        "feasible": recommendation["feasible"],
        "average_rate": recommendation["average_rate"],
        "rates": {row["bucket"]: row["rate"] for row in recommendation["buckets"]},
    }