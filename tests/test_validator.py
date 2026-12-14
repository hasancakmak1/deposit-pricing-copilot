"""Tests for ai_layer.validator. The first answer below is a real one from llama3.2:3b."""

from ai_layer.template import write_template
from ai_layer.validator import validate

WARNING = "Market rates for 1m, 3m, 6m, 1y are model estimates; EVDS has not published them yet."

FACTS = {
    "week_end": "2026-12-11",
    "feasible": True,
    "numbers": {
        "average_rate": 43.57, "total_volume_bn": 45.84, "funding_need_bn": 45.84, "term_share_pct": 25.0,
        "rate.1m": 43.25, "market_rate.1m": 43.44, "spread.1m": -0.19, "spread_min.1m": -0.38, "spread_max.1m": -0.09,
        "rate.3m": 44.78, "market_rate.3m": 44.15, "spread.3m": 0.63, "spread_min.3m": 0.29, "spread_max.3m": 1.33,
    },
    "directions": {"1m": "below market", "3m": "above market"},
    "warnings": [WARNING],
}

# Real answer from llama3.2:3b (temperature 0): numbers and directions are right, the warning is missing.
REAL_ANSWER = """The recommended deposit rates are:

- 1-month: 43.25%, 0.19 points below market
- 3-month: 44.78%, 0.63 points above market

The average recommended rate is 43.57%.

New deposits expected: TRY 45.84 billion. Funding need: TRY 45.84 billion."""

GOOD_ANSWER = REAL_ANSWER + "\n\nNote: market rates are model estimates. EVDS has not published them yet."


def test_real_answer_is_rejected_only_for_the_missing_warning():
    result = validate(REAL_ANSWER, FACTS)

    assert not result.passed
    assert result.problems == (f"A warning is missing: {WARNING}",)


def test_answer_with_the_warning_passes():
    assert validate(GOOD_ANSWER, FACTS).passed


def test_warning_in_other_words_passes():
    answer = REAL_ANSWER + "\n\nThe market rates are only estimated by a model, because EVDS has not published them."

    assert validate(answer, FACTS).passed


def test_made_up_number_is_caught():
    result = validate(GOOD_ANSWER.replace("43.57", "43.75"), FACTS)

    assert result.problems == ("The number 43.75 is not in the facts.",)


def test_rounded_number_is_caught():
    result = validate(GOOD_ANSWER.replace("44.78", "44.8"), FACTS)

    assert "The number 44.8 is not in the facts." in result.problems


def test_wrong_direction_is_caught():
    result = validate(GOOD_ANSWER.replace("0.63 points above", "0.63 points below"), FACTS)

    assert result.problems == ("The direction for the 3-month rate should be 'above market'.",)


def test_missing_rate_is_caught():
    answer = GOOD_ANSWER.replace("- 1-month: 43.25%, 0.19 points below market\n", "")

    assert "The 1-month rate 43.25% is missing." in validate(answer, FACTS).problems


def test_terms_and_dates_are_not_counted_as_numbers():
    answer = "For the week ending 2026-12-11 (December 11, 2026), a 1 year deposit and 6m terms:\n" + GOOD_ANSWER

    assert validate(answer, FACTS).passed


def test_one_sentence_with_two_rates_is_read_correctly():
    answer = ("The 1-month rate is 43.25%, below market, and the 3-month rate is 44.78%, above market. "
              "Average 43.57%. Market rates are model estimates; EVDS has not published them yet.")

    assert validate(answer, FACTS).passed


def test_template_always_passes():
    assert validate(write_template(FACTS), FACTS).passed