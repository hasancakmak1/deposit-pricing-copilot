"""Web API for the deposit pricing copilot."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, Query
from fastapi.responses import RedirectResponse

WEEKLY_PATH = Path("data") / "weekly_market.csv"

app = FastAPI(
    title="Deposit Pricing Copilot API",
    version="0.1.0",
    description="Market data and weekly deposit pricing recommendations for a synthetic bank.",
)


def load_weekly() -> pd.DataFrame:
    """Read the weekly market table produced by the data pipeline."""
    return pd.read_csv(WEEKLY_PATH, parse_dates=["week_end"], index_col="week_end")

@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Send visitors of the home page to the interactive docs."""
    return RedirectResponse(url="/docs")

@app.get("/health")
def health() -> dict:
    """Simple check that the service is running."""
    return {"status": "ok"}


@app.get("/market")
def market(
    weeks: Annotated[int, Query(ge=1, le=520, description="Number of recent weeks to return")] = 12,
) -> dict:
    """Recent weekly market data. Missing values are returned as null."""
    recent = load_weekly().tail(weeks).reset_index()
    recent["week_end"] = recent["week_end"].dt.strftime("%Y-%m-%d")
    records = json.loads(recent.to_json(orient="records"))
    return {"weeks": len(records), "latest_week": records[-1]["week_end"], "data": records}