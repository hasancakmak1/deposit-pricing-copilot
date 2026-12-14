"""Request and response schemas of the API, validated by Pydantic."""

from typing import Literal

from pydantic import BaseModel, Field

from models.optimizer import DEFAULT_GROWTH, DEFAULT_MAX_SPREAD, DEFAULT_MIN_TERM_SHARE


class RecommendRequest(BaseModel):
    """Settings for one recommendation. Every field has a sensible default."""

    growth: float = Field(
        DEFAULT_GROWTH, ge=-0.2, le=0.5, description="Funding growth target, e.g. 0.05 for +5%."
    )
    min_term_share: float = Field(
        DEFAULT_MIN_TERM_SHARE, ge=0.0, le=0.6, description="Minimum share of deposits longer than 1 month."
    )
    max_spread: float = Field(
        DEFAULT_MAX_SPREAD, gt=0.0, le=5.0, description="Largest allowed distance from the market rate, in points."
    )


class DepositRateEstimate(BaseModel):
    rate: float
    source: Literal["published", "nowcast"]
    model_r_squared: float | None = None


class Market(BaseModel):
    funding_cost: float
    funding_cost_change: float
    policy_rate: float
    tlref: float
    deposit_rates: dict[str, DepositRateEstimate]


class Settings(BaseModel):
    growth: float
    min_term_share: float
    max_spread: float
    steepness: float


class BucketRecommendation(BaseModel):
    bucket: str
    market_rate: float
    rate: float
    spread: float
    volume_bn: float


class Recommendation(BaseModel):
    buckets: list[BucketRecommendation]
    funding_need_bn: float
    total_volume_bn: float
    average_rate: float
    term_share: float
    annual_cost_bn: float
    at_spread_limit: list[str]
    feasible: bool
    message: str


class SpreadRange(BaseModel):
    min: float
    max: float


class Sensitivity(BaseModel):
    steepness_values: list[float]
    spread_range: dict[str, SpreadRange]


class RecommendationPackage(BaseModel):
    """Everything the dashboard and the AI layer need for one week."""

    week_end: str
    generated_at: str
    market: Market
    settings: Settings
    recommendation: Recommendation
    sensitivity: Sensitivity
    warnings: list[str]



class HistoryEntry(BaseModel):
    """Short record of one past recommendation."""

    generated_at: str
    week_end: str
    settings: Settings
    feasible: bool
    average_rate: float
    rates: dict[str, float]



class ScenarioRequest(RecommendRequest):
    """A permanent change in the CBRT funding cost, plus the usual pricing settings."""

    shock: float = Field(
        ..., ge=-10.0, le=10.0, description="Change in the funding cost in points, e.g. -1 for a 100 bp cut."
    )
    weeks: int = Field(8, ge=1, le=12, description="How many weeks after the change to show.")


class MarketStep(BaseModel):
    week: int
    rates: dict[str, float]


class ScenarioSnapshot(BaseModel):
    market_rates: dict[str, float]
    recommended_rates: dict[str, float]
    average_rate: float
    feasible: bool


class ScenarioResult(BaseModel):
    week_end: str
    shock: float
    weeks: int
    model_r_squared: dict[str, float]
    market_path: list[MarketStep]
    today: ScenarioSnapshot
    after: ScenarioSnapshot
    warnings: list[str]



class ExplainRequest(RecommendRequest):
    """Pricing settings, plus whether to ask the local language model."""

    use_llm: bool = Field(True, description="Ask the local language model. If false, the template text is used.")


class Explanation(BaseModel):
    """The text shown to the user, and how it was made."""

    week_end: str
    source: Literal["llm", "template"]
    text: str
    model: str | None = None
    note: str
    problems: list[str]
    rejected_text: str | None = None
    warnings: list[str]