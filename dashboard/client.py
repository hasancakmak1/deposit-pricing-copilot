"""Small client for the project's web API. The dashboard only talks to the API, never to the models.

Two ways to reach the API:
- over HTTP, when the API runs as its own server (API_URL, default http://127.0.0.1:8000);
- inside the same process, when API_URL is "inprocess" (used for the online demo,
  where only one app can run). The requests go through the same FastAPI app,
  with the same validation, but without a network.
"""

import os
from functools import cache

import requests

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
IN_PROCESS = API_URL == "inprocess"
TIMEOUT_SECONDS = 90  # /explain may wait for the language model


class APIError(RuntimeError):
    """The API could not be reached or returned an error."""


@cache
def _in_process_client():
    from fastapi.testclient import TestClient

    from api.main import app

    return TestClient(app, raise_server_exceptions=False)


def _send(method: str, path: str, **kwargs):
    if IN_PROCESS:
        return _in_process_client().request(method, path, **kwargs)
    try:
        return requests.request(method, f"{API_URL}{path}", timeout=TIMEOUT_SECONDS, **kwargs)
    except requests.RequestException as error:
        raise APIError(f"The API is not reachable at {API_URL}.") from error


def _call(method: str, path: str, **kwargs) -> dict | list:
    response = _send(method, path, **kwargs)
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise APIError(f"The API returned {response.status_code}: {detail}")
    return response.json()


def health() -> dict:
    return _call("GET", "/health")


def market(weeks: int = 52) -> dict:
    return _call("GET", "/market", params={"weeks": weeks})


def recommend(settings: dict) -> dict:
    return _call("POST", "/recommend", json=settings)



def scenario(settings: dict) -> dict:
    return _call("POST", "/scenario", json=settings)



def explain(settings: dict) -> dict:
    return _call("POST", "/explain", json=settings)


def history(limit: int = 20) -> list:
    return _call("GET", "/history", params={"limit": limit})