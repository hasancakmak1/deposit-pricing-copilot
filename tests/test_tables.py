"""Tests for dashboard.tables, using small hand-made API answers."""

import math

import pandas as pd

from dashboard.tables import SERIES_NAMES, bucket_table, market_frame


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