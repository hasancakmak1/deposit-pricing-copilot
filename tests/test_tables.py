"""Tests for dashboard.tables, using small hand-made API answers."""

import math

import pandas as pd

from dashboard.tables import (
    SERIES_NAMES,
    bucket_table,
    history_table,
    market_frame,
    scenario_path,
    scenario_table,
)

def make_package():
    return {
        "market": {"deposit_rates": {"1m": {"rate": 43.4426, "source": "nowcast"}}},
        "recommendation": {
            "buckets": [{"bucket": "1m", "market_rate": 43.4426, "rate": 43.2533, "spread": -0.1893, "volume_bn": 34.3783}]
        },
        "sensitivity": {"spread_range": {"1m": {"min": -0.3785, "max": -0.0946}}},
    }


def make_market():
    row = {column: 40.0 for column in SERIES_NAMES}
    return {
        "data": [
            {"week_end": "2026-12-04", **row},
            {"week_end": "2026-12-11", **row, "deposit_rate_3m": None},
        ]
    }


def test_bucket_table_uses_readable_names_and_rounds():
    row = bucket_table(make_package()).iloc[0]

    assert row["Term"] == "1 month"
    assert row["Recommended rate (%)"] == 43.25
    assert row["Spread range (points)"] == "-0.38 to -0.09"


def test_market_frame_is_indexed_by_date_with_readable_names():
    frame = market_frame(make_market())

    assert isinstance(frame.index, pd.DatetimeIndex)
    assert list(frame.columns) == list(SERIES_NAMES.values())


def test_missing_values_stay_empty():
    frame = market_frame(make_market())

    assert math.isnan(frame["3-month deposit"].iloc[-1])
    assert frame["CBRT funding cost"].iloc[-1] == 40.0



def make_scenario():
    return {
        "market_path": [
            {"week": 0, "rates": {"1m": 43.15, "3m": 43.51}},
            {"week": 1, "rates": {"1m": 43.07, "3m": 43.38}},
        ],
        "today": {
            "market_rates": {"1m": 43.44, "3m": 44.15},
            "recommended_rates": {"1m": 43.2533, "3m": 44.7763},
        },
        "after": {
            "market_rates": {"1m": 42.71, "3m": 43.24},
            "recommended_rates": {"1m": 42.5197, "3m": 43.8747},
        },
    }


def test_scenario_path_has_one_row_per_week_and_one_column_per_term():
    frame = scenario_path(make_scenario())

    assert list(frame.index) == [0, 1]
    assert list(frame.columns) == ["1 month", "3 months"]
    assert frame.loc[1, "3 months"] == 43.38


def test_scenario_table_shows_the_change_in_the_recommendation():
    row = scenario_table(make_scenario()).set_index("Term").loc["3 months"]

    assert row["Recommended today (%)"] == 44.78
    assert row["Recommended after (%)"] == 43.87
    assert row["Change (points)"] == -0.9



def test_history_table_shows_settings_in_percent_and_one_column_per_term():
    entries = [{
        "generated_at": "2026-12-14T11:56:24+00:00",
        "week_end": "2026-12-11",
        "settings": {"growth": 0.1, "min_term_share": 0.25, "max_spread": 3.0, "steepness": 0.8},
        "feasible": True,
        "average_rate": 44.0157,
        "rates": {"1m": 43.652, "3m": 45.368},
    }]

    row = history_table(entries).iloc[0]

    assert row["Saved at (UTC)"] == "2026-12-14 11:56"
    assert row["Growth target (%)"] == 10.0
    assert row["Average rate (%)"] == 44.02
    assert row["3 months (%)"] == 45.37


def test_empty_history_gives_empty_table():
    assert history_table([]).empty