"""Tests for models.passthrough, using synthetic data with a known answer."""

import numpy as np
import pandas as pd
import pytest

from models import passthrough


def make_weekly(n_weeks=300, last_target_missing=False):
    """Driver follows a random walk; the target reacts with 0.6 now and 0.3 a week later."""
    rng = np.random.default_rng(seed=42)
    index = pd.date_range("2015-01-02", periods=n_weeks, freq="W-FRI", name="week_end")
    driver_changes = rng.normal(0, 1, n_weeks)
    target_changes = 0.6 * driver_changes + 0.3 * np.roll(driver_changes, 1)
    target_changes[0] = 0.0
    weekly = pd.DataFrame({
        "funding_cost": 30 + np.cumsum(driver_changes),
        "deposit_rate_3m": 35 + np.cumsum(target_changes),
    }, index=index)
    if last_target_missing:
        weekly.iloc[-1, weekly.columns.get_loc("deposit_rate_3m")] = np.nan
    return weekly


def test_fit_recovers_known_pass_through():
    model = passthrough.fit(make_weekly(), start="2015-01-01", excluded=None)

    assert model.betas == pytest.approx([0.6, 0.3, 0.0, 0.0, 0.0], abs=1e-6)
    assert model.cumulative().iloc[1] == pytest.approx(0.9, abs=1e-6)
    assert model.r_squared == pytest.approx(1.0, abs=1e-6)


def test_excluded_period_and_following_lags_are_dropped():
    weekly = make_weekly()
    full = passthrough.build_dataset(weekly, start="2015-01-01", excluded=None)
    cut = passthrough.build_dataset(
        weekly, start="2015-01-01", excluded=("2016-01-01", "2016-12-31")
    )

    assert cut.loc["2016-01-01":"2017-01-28"].empty
    assert len(cut) < len(full)


def test_scenario_follows_cumulative_pass_through():
    model = passthrough.PassThroughModel(
        "deposit_rate_3m", "funding_cost", 0.0, np.array([0.5, 0.3, 0.1, 0.0, 0.0]), 1.0, 100
    )

    path = model.scenario(2.0, weeks=6)

    assert list(path.round(6)) == [1.0, 1.6, 1.8, 1.8, 1.8, 1.8, 1.8]


def test_nowcast_fills_the_missing_latest_week():
    weekly = make_weekly(last_target_missing=True)
    model = passthrough.fit(weekly, start="2015-01-01", excluded=None)

    week, value = passthrough.nowcast(model, weekly)

    driver_changes = weekly["funding_cost"].diff()
    expected = weekly["deposit_rate_3m"].iloc[-2] + 0.6 * driver_changes.iloc[-1] + 0.3 * driver_changes.iloc[-2]
    assert week == weekly.index[-1]
    assert value == pytest.approx(expected, abs=1e-6)


def test_fit_needs_enough_weeks():
    with pytest.raises(ValueError):
        passthrough.fit(make_weekly(n_weeks=5), start="2015-01-01", excluded=None)