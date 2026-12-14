"""Tests for ai_layer.explain. The language model is replaced by fakes."""

import pytest

from ai_layer import explain as explain_module
from ai_layer.explain import explain
from ai_layer.facts import build_facts
from ai_layer.llm import LLMError
from ai_layer.template import write_template

WARNING = "Market rates for 1m, 3m are model estimates; EVDS has not published them yet."


def make_package():
    rows = [("1m", 43.4426, 43.2533, 34.3783), ("3m", 44.1458, 44.7763, 9.5736)]
    return {
        "week_end": "2026-12-11",
        "market": {
            "funding_cost": 39.0, "funding_cost_change": 0.104, "policy_rate": 36.0, "tlref": 38.9938,
            "deposit_rates": {name: {"rate": market, "source": "nowcast"} for name, market, _, _ in rows},
        },
        "settings": {"growth": 0.0, "min_term_share": 0.25, "max_spread": 3.0, "steepness": 0.8},
        "recommendation": {
            "buckets": [
                {"bucket": name, "market_rate": market, "rate": rate, "spread": rate - market, "volume_bn": volume}
                for name, market, rate, volume in rows
            ],
            "funding_need_bn": 43.95, "total_volume_bn": 43.95, "average_rate": 43.5671,
            "term_share": 0.25, "annual_cost_bn": 19.15, "feasible": True,
        },
        "sensitivity": {"spread_range": {"1m": {"min": -0.38, "max": -0.09}, "3m": {"min": 0.29, "max": 1.33}}},
        "warnings": [WARNING],
    }


def use_fake_llm(monkeypatch, answer=None, error=None):
    def fake_write_llm(facts, model):
        if error:
            raise error
        return answer

    monkeypatch.setattr(explain_module, "write_llm", fake_write_llm)


def test_correct_llm_answer_is_used(monkeypatch):
    package = make_package()
    good_answer = write_template(build_facts(package))  # the template always passes the validator
    use_fake_llm(monkeypatch, answer=good_answer)

    result = explain(package)

    assert result["source"] == "llm"
    assert result["text"] == good_answer
    assert result["problems"] == []


def test_answer_without_the_warning_falls_back_to_the_template(monkeypatch):
    package = make_package()
    bad_answer = "The 1-month rate is 43.25%, below market. The 3-month rate is 44.78%, above market."
    use_fake_llm(monkeypatch, answer=bad_answer)

    result = explain(package)

    assert result["source"] == "template"
    assert result["text"] == write_template(build_facts(package))
    assert result["rejected_text"] == bad_answer
    assert result["problems"] == [f"A warning is missing: {WARNING}"]


def test_model_not_running_falls_back_to_the_template(monkeypatch):
    use_fake_llm(monkeypatch, error=LLMError("Ollama did not answer"))

    result = explain(make_package())

    assert result["source"] == "template"
    assert "not available" in result["note"]


def test_template_only_mode_never_calls_the_model(monkeypatch):
    use_fake_llm(monkeypatch, error=AssertionError("the model should not be called"))

    result = explain(make_package(), use_llm=False)

    assert result["source"] == "template"
    assert result["model"] is None


@pytest.mark.parametrize("use_llm", [True, False])
def test_warnings_are_always_returned(monkeypatch, use_llm):
    use_fake_llm(monkeypatch, error=LLMError("down"))

    assert explain(make_package(), use_llm=use_llm)["warnings"] == [WARNING]