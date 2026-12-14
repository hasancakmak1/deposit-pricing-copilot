"""Tests for the web API. Each test runs in a temporary folder, so data/ is never touched."""

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from ai_layer import explain as explain_module
from ai_layer.llm import LLMError

REAL_DATA = Path(__file__).resolve().parent.parent / "data" / "weekly_market.csv"
client = TestClient(app)


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """A temporary project folder that holds a copy of the market data."""
    (tmp_path / "data").mkdir()
    shutil.copy(REAL_DATA, tmp_path / "data" / "weekly_market.csv")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_redirects_to_docs():
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/docs"


def test_market_returns_the_requested_weeks(workdir):
    response = client.get("/market", params={"weeks": 3})
    body = response.json()

    assert response.status_code == 200
    assert body["weeks"] == 3
    assert len(body["data"]) == 3
    assert body["latest_week"] == body["data"][-1]["week_end"]


def test_market_rejects_zero_weeks(workdir):
    assert client.get("/market", params={"weeks": 0}).status_code == 422


def test_missing_data_gives_503(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # empty folder: no data/weekly_market.csv

    response = client.get("/market")

    assert response.status_code == 503
    assert "pipeline" in response.json()["detail"]


def test_recommend_with_default_settings(workdir):
    response = client.post("/recommend", json={})
    body = response.json()

    assert response.status_code == 200
    assert [row["bucket"] for row in body["recommendation"]["buckets"]] == ["1m", "3m", "6m", "1y"]
    assert body["settings"]["growth"] == 0.0


def test_recommend_rejects_too_high_growth(workdir):
    response = client.post("/recommend", json={"growth": 2})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "growth"]


def test_recommendations_are_logged_in_history(workdir):
    client.post("/recommend", json={})
    client.post("/recommend", json={"growth": 0.1})

    entries = client.get("/history").json()

    assert [entry["settings"]["growth"] for entry in entries] == [0.1, 0.0]
    assert (workdir / "data" / "recommendations.duckdb").exists()


def test_scenario_requires_a_shock(workdir):
    assert client.post("/scenario", json={}).status_code == 422


def test_rate_cut_lowers_the_recommendation(workdir):
    response = client.post("/scenario", json={"shock": -1})
    body = response.json()

    assert response.status_code == 200
    assert len(body["market_path"]) == 9  # weeks 0..8
    assert body["after"]["average_rate"] < body["today"]["average_rate"]



def test_explain_without_llm_returns_the_template(workdir):
    response = client.post("/explain", json={"use_llm": False})
    body = response.json()

    assert response.status_code == 200
    assert body["source"] == "template"
    assert body["text"].startswith("Deposit pricing for the week ending")


def test_explain_falls_back_when_the_model_is_down(workdir, monkeypatch):
    def model_down(facts, model):
        raise LLMError("Ollama did not answer")

    monkeypatch.setattr(explain_module, "write_llm", model_down)

    body = client.post("/explain", json={}).json()

    assert body["source"] == "template"
    assert "not available" in body["note"]