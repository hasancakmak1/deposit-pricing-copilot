"""Web API for the deposit pricing copilot."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse

from ai_layer.explain import explain
from api import history
from api.schemas import (
    ExplainRequest,
    Explanation,
    HistoryEntry,
    RecommendationPackage,
    RecommendRequest,
    ScenarioRequest,
    ScenarioResult,
)
from models.recommend import recommend
from models.scenario import run_scenario

WEEKLY_PATH = Path("data") / "weekly_market.csv"

app = FastAPI(
    title="Deposit Pricing Copilot API",
    version="0.5.0",
    description="Market data and weekly deposit pricing recommendations for a synthetic bank.",
)


def load_weekly() -> pd.DataFrame:
    """Read the weekly market table produced by the data pipeline."""
    if not WEEKLY_PATH.exists():
        raise HTTPException(
            status_code=503, detail="Market data is not available. Run the data pipeline first."
        )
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


@app.post("/recommend", response_model=RecommendationPackage)
def recommend_rates(request: RecommendRequest) -> dict:
    """This week's deposit pricing recommendation for the given settings."""
    package = recommend(
        load_weekly(),
        growth=request.growth,
        min_term_share=request.min_term_share,
        max_spread=request.max_spread,
    )
    history.save(package)
    return package


@app.get("/history", response_model=list[HistoryEntry])
def recommendation_history(
    limit: Annotated[int, Query(ge=1, le=100, description="Number of recent recommendations to return")] = 10,
) -> list[dict]:
    """Past recommendations, newest first. Every call to /recommend is logged."""
    return [history.summarize(package) for package in history.load(limit)]


@app.post("/scenario", response_model=ScenarioResult)
def scenario(request: ScenarioRequest) -> dict:
    """What if the funding cost changes permanently? Market paths and the recommendation before and after."""
    return run_scenario(
        load_weekly(),
        shock=request.shock,
        weeks=request.weeks,
        growth=request.growth,
        min_term_share=request.min_term_share,
        max_spread=request.max_spread,
    )


@app.post("/explain", response_model=Explanation)
def explain_recommendation(request: ExplainRequest) -> dict:
    """This week's recommendation in plain English. Language model text is only shown if it passes the validator."""
    package = recommend(
        load_weekly(),
        growth=request.growth,
        min_term_share=request.min_term_share,
        max_spread=request.max_spread,
    )
    return explain(package, use_llm=request.use_llm)