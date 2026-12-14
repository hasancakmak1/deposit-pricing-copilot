"""Tests for ai_layer.llm. The Ollama server is replaced by a fake, so no model is needed."""

import pytest
import requests

from ai_layer import llm


def make_facts(warnings=("Rates are model estimates.",), feasible=True):
    return {
        "week_end": "2026-12-11",
        "feasible": feasible,
        "numbers": {
            "average_rate": 43.57,
            "total_volume_bn": 45.84,
            "funding_need_bn": 45.84,
            "rate.1m": 43.25, "market_rate.1m": 43.44, "spread.1m": -0.19,
            "rate.3m": 44.78, "market_rate.3m": 44.15, "spread.3m": 0.63,
        },
        "directions": {"1m": "below market", "3m": "above market"},
        "warnings": list(warnings),
    }


class FakeResponse:
    def __init__(self, content):
        self.content = content

    def raise_for_status(self):
        pass

    def json(self):
        return {"message": {"role": "assistant", "content": self.content}}


def test_prompt_gives_spreads_without_a_sign():
    prompt = llm.build_prompt(make_facts())

    assert "1-month: recommended 43.25%, market 43.44%, 0.19 points below market" in prompt
    assert "-0.19" not in prompt


def test_prompt_lists_every_warning():
    prompt = llm.build_prompt(make_facts(warnings=("First.", "Second.")))

    assert "- First." in prompt
    assert "- Second." in prompt


def test_prompt_says_none_when_there_are_no_warnings():
    assert "WARNINGS:\n- None" in llm.build_prompt(make_facts(warnings=()))


def test_prompt_mentions_an_infeasible_plan():
    assert "No pricing plan meets all the targets" in llm.build_prompt(make_facts(feasible=False))


def test_answer_is_returned_without_extra_spaces(monkeypatch):
    sent = {}

    def fake_post(url, json, timeout):
        sent.update(url=url, body=json)
        return FakeResponse("  The 1-month rate is 43.25%.  \n")

    monkeypatch.setattr(llm.requests, "post", fake_post)

    answer = llm.ask_ollama("system", "prompt", model="test-model", url="http://test")

    assert answer == "The 1-month rate is 43.25%."
    assert sent["url"] == "http://test/api/chat"
    assert sent["body"]["model"] == "test-model"
    assert sent["body"]["stream"] is False


def test_unreachable_server_raises_llm_error(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(llm.requests, "post", fake_post)

    with pytest.raises(llm.LLMError, match="did not answer"):
        llm.ask_ollama("system", "prompt")


def test_empty_answer_raises_llm_error(monkeypatch):
    monkeypatch.setattr(llm.requests, "post", lambda url, json, timeout: FakeResponse("   "))

    with pytest.raises(llm.LLMError, match="empty"):
        llm.ask_ollama("system", "prompt")