"""Tests for ai_layer.template, using small hand-made facts."""

from ai_layer.template import write_template


def make_facts(feasible=True, spread_3m=0.63, warnings=("Rates are model estimates.",)):
    return {
        "week_end": "2026-12-11",
        "feasible": feasible,
        "numbers": {
            "average_rate": 43.57,
            "total_volume_bn": 45.84,
            "funding_need_bn": 45.84,
            "term_share_pct": 25.0,
            "rate.1m": 43.25, "spread.1m": -0.19, "spread_min.1m": -0.38, "spread_max.1m": -0.09,
            "rate.3m": 44.78, "spread.3m": spread_3m, "spread_min.3m": 0.29, "spread_max.3m": 1.33,
        },
        "directions": {
            "1m": "below market",
            "3m": "at market" if abs(spread_3m) <= 0.05 else "above market",
        },
        "warnings": list(warnings),
    }


def test_every_recommended_rate_is_shown():
    text = write_template(make_facts())

    assert "1-month: 43.25% (0.19 points below market)" in text
    assert "3-month: 44.78% (0.63 points above market)" in text


def test_small_spread_is_called_at_market():
    text = write_template(make_facts(spread_3m=0.02))

    assert "3-month: 44.78% (at the market rate)" in text


def test_every_warning_is_kept_word_for_word():
    text = write_template(make_facts(warnings=("First warning.", "Second warning.")))

    assert "- First warning." in text
    assert "- Second warning." in text


def test_no_warning_section_when_there_are_no_warnings():
    assert "Warnings:" not in write_template(make_facts(warnings=()))


def test_infeasible_plan_is_said_first():
    text = write_template(make_facts(feasible=False))

    assert text.index("No pricing plan meets all the targets") < text.index("Recommended rates:")


def test_range_shows_signs():
    assert "1-month: from -0.38 to -0.09 points" in write_template(make_facts())