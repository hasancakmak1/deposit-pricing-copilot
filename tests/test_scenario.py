"""Tests for models.scenario, using synthetic markets with a known pass-through."""

import numpy as np
import pandas as pd
import pytest

from models.scenario import run_scenario

BUCKETS = ("1m", "3m", "6m", "1y")


def make_weekly(seed=0):
    """Deposit rates pass on half of a funding cost change at once and the other half a week later."""
    index = pd.date_range("2010-01-01", "2026-12-11", freq="W-FRI", name="week_end")
    rng = np.random.default_rng(seed)
    funding_change = rng.normal(0, 0.5, len(index))
    funding = 40 + np.cumsum(funding_change)
    deposit_change = 0.5 * funding_change + 0.5 * np.concatenate([[0.0], funding_change[:-1]])

    weekly = pd.DataFrame({"funding_cost": funding}, index=index)
    for spread, name in zip((1.0, 1.5, 0.5, 0.0), BUCKETS):
        weekly[f"deposit_rate_{name}"] = 40 + spread + np.cumsum(deposit_change)
    weekly["sector_tl_deposits"] = 2.0e10
    return weekly


def test_full_pass_through_moves_every_market_rate_by_the_shock():
    weekly = make_weekly()

    result = run_scenario(weekly, shock=-1.0, weeks=4)

    for name in BUCKETS:
        today = result["today"]["market_rates"][name]
        assert result["market_path"][0]["rates"][name] == pytest.approx(today - 0.5, abs=1e-3)
        assert result["after"]["market_rates"][name] == pytest.approx(today - 1.0, abs=1e-3)


def test_path_has_one_entry_per_week():
    result = run_scenario(make_weekly(), shock=1.0, weeks=6)

    assert [step["week"] for step in result["market_path"]] == list(range(7))


def test_zero_shock_changes_nothing():
    result = run_scenario(make_weekly(), shock=0.0)

    assert result["after"]["recommended_rates"] == pytest.approx(result["today"]["recommended_rates"])


def test_recommendation_follows_the_market_down():
    result = run_scenario(make_weekly(), shock=-2.0)

    assert result["after"]["average_rate"] < result["today"]["average_rate"]
    assert result["after"]["feasible"]


def test_well_fitting_models_give_no_warning():
    result = run_scenario(make_weekly(), shock=-1.0)

    assert all(value > 0.99 for value in result["model_r_squared"].values())
    assert result["warnings"] == []