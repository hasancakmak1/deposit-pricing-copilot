"""Tests for models.optimizer, using small problems with a known answer."""

import json

import numpy as np
import pytest

from models.demand import DemandCurve
from models.optimizer import PricingProblem, optimize


def make_problem(market=(42.0, 42.0), maturing=(10.0, 10.0), growth=0.0, min_term_share=0.0):
    maturing = np.array(maturing)
    return PricingProblem(
        buckets=("1m", "3m"),
        market_rates=np.array(market, dtype=float),
        maturing=maturing,
        is_term=np.array([False, True]),
        funding_need=float(maturing.sum() * (1 + growth)),
        min_term_share=min_term_share,
        max_spread=3.0,
        demand=DemandCurve(),
    )


def test_identical_buckets_stay_at_the_market_rate():
    result = optimize(make_problem())

    assert result.feasible
    assert result.table["spread"].to_numpy() == pytest.approx([0.0, 0.0], abs=1e-3)


def test_cheaper_bucket_gets_the_higher_spread():
    result = optimize(make_problem(market=(44.0, 40.0)))

    spreads = result.table["spread"]
    assert spreads["3m"] > spreads["1m"]


def test_funding_need_is_met():
    result = optimize(make_problem(growth=0.10))

    assert result.feasible
    assert result.total_volume >= result.funding_need - 1e-6


def test_minimum_term_share_is_met():
    result = optimize(make_problem(min_term_share=0.6))

    assert result.feasible
    assert result.term_share >= 0.6 - 1e-6


def test_more_growth_costs_more():
    low = optimize(make_problem(growth=0.0))
    high = optimize(make_problem(growth=0.2))

    assert high.average_rate > low.average_rate


def test_impossible_need_is_reported():
    # Even 3 points above the market, the capture ratio stays below 2.
    result = optimize(make_problem(growth=1.0))

    assert not result.feasible
    assert "funding need" in result.message
    assert set(result.at_spread_limit) == {"1m", "3m"}


def test_result_can_be_written_as_json():
    data = optimize(make_problem()).to_dict()

    text = json.dumps(data)

    assert json.loads(text)["buckets"][0]["bucket"] == "1m"

def test_every_violated_constraint_is_named():
    # Doubling the need is impossible, and 90% term funding is impossible too.
    result = optimize(make_problem(growth=1.0, min_term_share=0.9))

    assert "funding need" in result.message
    assert "minimum term share" in result.message