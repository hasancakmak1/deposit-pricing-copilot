"""Tests for models.recommend, using a synthetic weekly market table."""

import json

import numpy as np
import pandas as pd

from models.recommend import recommend

BUCKET_COLUMNS = ["deposit_rate_1m", "deposit_rate_3m", "deposit_rate_6m", "deposit_rate_1y"]


def make_weekly(n_weeks=300, latest_published=True):
    """Funding cost follows a random walk; deposit rates follow it with some noise."""
    rng = np.random.default_rng(seed=7)
    index = pd.date_range("2015-01-02", periods=n_weeks, freq="W-FRI", name="week_end")
    funding_changes = rng.normal(0, 0.5, n_weeks)
    weekly = pd.DataFrame({"funding_cost": 30 + np.cumsum(funding_changes)}, index=index)
    for offset, column in enumerate(BUCKET_COLUMNS):
        changes = 0.7 * funding_changes + rng.normal(0, 0.1, n_weeks)
        weekly[column] = 33 - offset * 0.5 + np.cumsum(changes)
    weekly["policy_rate"] = 30.0
    weekly["tlref"] = weekly["funding_cost"] - 0.2
    weekly["sector_tl_deposits"] = 20_000_000_000.0
    if not latest_published:
        weekly.iloc[-1, [weekly.columns.get_loc(c) for c in BUCKET_COLUMNS]] = np.nan
    return weekly


def test_package_is_json_ready_and_complete():
    package = recommend(make_weekly())

    data = json.loads(json.dumps(package))

    assert set(data) == {"week_end", "generated_at", "market", "settings", "recommendation", "sensitivity", "warnings"}
    assert data["recommendation"]["feasible"]


def test_published_rates_are_used_when_available():
    package = recommend(make_weekly(latest_published=True))

    sources = {estimate["source"] for estimate in package["market"]["deposit_rates"].values()}
    assert sources == {"published"}


def test_missing_rates_are_nowcast_and_flagged():
    package = recommend(make_weekly(latest_published=False))

    sources = {estimate["source"] for estimate in package["market"]["deposit_rates"].values()}
    assert sources == {"nowcast"}
    assert any("model estimates" in warning for warning in package["warnings"])


def test_base_spread_lies_inside_the_sensitivity_range():
    package = recommend(make_weekly())

    for row in package["recommendation"]["buckets"]:
        spread_range = package["sensitivity"]["spread_range"][row["bucket"]]
        assert spread_range["min"] - 1e-9 <= row["spread"] <= spread_range["max"] + 1e-9


def test_impossible_growth_is_warned_about():
    package = recommend(make_weekly(), growth=1.0)

    assert not package["recommendation"]["feasible"]
    assert any("Cannot meet" in warning for warning in package["warnings"])