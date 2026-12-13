"""Tests for data_pipeline.transform."""

import numpy as np
import pandas as pd

from data_pipeline import transform


def test_daily_series_are_averaged_per_week():
    raw = pd.DataFrame({
        "series_name": ["funding_cost"] * 5 + ["deposit_rate_3m"],
        "date": pd.to_datetime([
            "2026-01-12", "2026-01-13", "2026-01-14", "2026-01-15", "2026-01-16",
            "2026-01-16",
        ]),
        "value": [10.0, 12.0, 14.0, np.nan, 16.0, 45.0],
    })

    weekly = transform.to_weekly(raw)

    friday = pd.Timestamp("2026-01-16")
    assert weekly.index[-1] == friday
    # The holiday (NaN) is skipped: (10 + 12 + 14 + 16) / 4 = 13.
    assert weekly.loc[friday, "funding_cost"] == 13.0
    assert weekly.loc[friday, "deposit_rate_3m"] == 45.0


def test_policy_rate_is_the_last_decision_before_week_end():
    weekly = pd.DataFrame(
        {"deposit_rate_3m": [1.0, 2.0, 3.0, 4.0]},
        index=pd.to_datetime(["2009-01-02", "2026-01-16", "2026-01-23", "2026-10-30"]),
    )
    policy_rates = pd.DataFrame({
        "effective_date": pd.to_datetime(["2025-12-12", "2026-01-23", "2026-10-23"]),
        "policy_rate": [38.0, 37.0, 36.0],
    })

    result = transform.add_policy_rate(weekly, policy_rates)

    assert np.isnan(result["policy_rate"].iloc[0])  # before the first decision
    assert list(result["policy_rate"].iloc[1:]) == [38.0, 37.0, 36.0]
    assert len(result) == 4


def test_policy_rate_file_is_valid():
    rates = transform.load_policy_rates()

    assert rates["effective_date"].is_unique
    assert rates["effective_date"].is_monotonic_increasing
    assert rates["policy_rate"].between(0, 100).all()
    assert rates["effective_date"].iloc[0] == pd.Timestamp("2010-05-20")