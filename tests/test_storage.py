"""Tests for data_pipeline.storage. Each test uses a temporary database file."""

import numpy as np
import pandas as pd

from data_pipeline import storage


def make_df(values):
    return pd.DataFrame({
        "date": pd.to_datetime(["02-01-2026", "09-01-2026", "16-01-2026"], format="%d-%m-%Y"),
        "test_series": values,
    })


def count_rows(con):
    return con.execute("SELECT COUNT(*) FROM raw_observations").fetchone()[0]


def test_saving_twice_does_not_duplicate_rows(tmp_path):
    con = storage.get_connection(tmp_path / "test.duckdb")
    df = make_df([1.0, 2.0, 3.0])

    storage.save_raw(con, df, "test_series")
    storage.save_raw(con, df, "test_series")

    assert count_rows(con) == 3


def test_saving_again_updates_values(tmp_path):
    con = storage.get_connection(tmp_path / "test.duckdb")
    storage.save_raw(con, make_df([1.0, 2.0, 3.0]), "test_series")
    storage.save_raw(con, make_df([1.0, 2.0, 99.0]), "test_series")

    stored = storage.load_raw(con, "test_series")

    assert count_rows(con) == 3
    assert stored["value"].iloc[-1] == 99.0


def test_missing_values_are_stored_as_null(tmp_path):
    con = storage.get_connection(tmp_path / "test.duckdb")
    storage.save_raw(con, make_df([1.0, np.nan, 3.0]), "test_series")

    nulls = con.execute(
        "SELECT COUNT(*) FROM raw_observations WHERE value IS NULL"
    ).fetchone()[0]

    assert nulls == 1