"""Tests for dashboard.client. The API is replaced by fakes, so no server is needed."""

import pytest
import requests

from dashboard import client


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body
        self.text = str(body)

    def json(self):
        return self.body


def test_answer_is_returned_as_json(monkeypatch):
    sent = {}

    def fake_request(method, url, timeout, **kwargs):
        sent.update(method=method, url=url, kwargs=kwargs)
        return FakeResponse(200, {"status": "ok"})

    monkeypatch.setattr(client.requests, "request", fake_request)

    assert client.health() == {"status": "ok"}
    assert sent["method"] == "GET"
    assert sent["url"].endswith("/health")


def test_settings_are_sent_as_json_body(monkeypatch):
    sent = {}

    def fake_request(method, url, timeout, **kwargs):
        sent.update(method=method, kwargs=kwargs)
        return FakeResponse(200, {})

    monkeypatch.setattr(client.requests, "request", fake_request)

    client.recommend({"growth": 0.1})

    assert sent["method"] == "POST"
    assert sent["kwargs"]["json"] == {"growth": 0.1}


def test_server_not_running_raises_api_error(monkeypatch):
    def fake_request(method, url, timeout, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(client.requests, "request", fake_request)

    with pytest.raises(client.APIError, match="not reachable"):
        client.health()


def test_error_detail_from_the_api_is_shown(monkeypatch):
    body = {"detail": "Market data is not available. Run the data pipeline first."}
    monkeypatch.setattr(client.requests, "request", lambda method, url, timeout, **kwargs: FakeResponse(503, body))

    with pytest.raises(client.APIError, match="503: Market data is not available"):
        client.market()



def test_history_sends_the_limit(monkeypatch):
    sent = {}

    def fake_request(method, url, timeout, **kwargs):
        sent.update(url=url, kwargs=kwargs)
        return FakeResponse(200, [])

    monkeypatch.setattr(client.requests, "request", fake_request)

    assert client.history(limit=5) == []
    assert sent["url"].endswith("/history")
    assert sent["kwargs"]["params"] == {"limit": 5}

def test_in_process_mode_needs_no_server(monkeypatch):
    monkeypatch.setattr(client, "IN_PROCESS", True)

    assert client.health() == {"status": "ok"}


def test_in_process_mode_shows_api_errors(monkeypatch, tmp_path):
    monkeypatch.setattr(client, "IN_PROCESS", True)
    monkeypatch.chdir(tmp_path)  # empty folder: no market data

    with pytest.raises(client.APIError, match="503"):
        client.market()
