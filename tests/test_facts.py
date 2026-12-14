"""Tests for ai_layer.facts, using a small hand-made package."""

import pytest

from ai_layer.facts import build_facts


def make_package(spread_1m=-0.1893, spread_3m=0.6305, source="nowcast", warnings=("Example warning.",)):
    return {
        "week_end": "2026-12-11",
        "market": {
            "funding_cost": 39.0,
            "funding_cost_change": 0.104,
            "policy_rate": 36.0,
            "tlref": 38.9938,
            "deposit_rates": {
                "1m": {"rate": 43.4426, "source": source},
                "3m": {"rate": 44.1458, "source": "published"},
            },
        },
        "settings": {"growth": 0.05, "min_term_share": 0.25, "max_spread": 3.0, "steepness": 0.8},
        "recommendation": {
            "buckets": [
                {"bucket": "1m", "market_rate": 43.4426, "rate": 43.4426 + spread_1m,
                 "spread": spread_1m, "volume_bn": 34.3783},
                {"bucket": "3m", "market_rate": 44.1458, "rate": 44.1458 + spread_3m,
                 "spread": spread_3m, "volume_bn": 9.5736},
            ],
            "funding_need_bn": 43.95,
            "total_volume_bn": 43.95,
            "average_rate": 43.573,
            "term_share": 0.25,
            "annual_cost_bn": 19.9729,
            "feasible": True,
        },
        "sensitivity": {
            "spread_range": {"1m": {"min": -0.3785, "max": -0.0946}, "3m": {"min": 0.2884, "max": 1.3331}},
        },
        "warnings": list(warnings),
    }


def test_numbers_are_rounded_to_two_decimals():
    numbers = build_facts(make_package())["numbers"]

    assert numbers["rate.1m"] == 43.25
    assert numbers["spread.3m"] == 0.63
    assert numbers["tlref"] == 38.99


def test_shares_are_given_in_percent():
    numbers = build_facts(make_package())["numbers"]

    assert numbers["term_share_pct"] == 25.0
    assert numbers["growth_pct"] == 5.0


@pytest.mark.parametrize(
    "spread, expected",
    [(0.63, "above market"), (-0.19, "below market"), (0.03, "at market"), (-0.05, "at market")],
)
def test_direction_follows_the_spread(spread, expected):
    facts = build_facts(make_package(spread_3m=spread))

    assert facts["directions"]["3m"] == expected


def test_only_nowcast_buckets_are_marked_as_estimated():
    assert build_facts(make_package())["estimated_buckets"] == ["1m"]
    assert build_facts(make_package(source="published"))["estimated_buckets"] == []


def test_warnings_are_kept_word_for_word():
    facts = build_facts(make_package(warnings=("First.", "Second.")))

    assert facts["warnings"] == ["First.", "Second."]