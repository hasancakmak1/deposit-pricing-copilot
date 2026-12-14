"""Deposit pricing optimizer: the cheapest rates that still collect the funding need.

Formulation (see docs/analysis.md, Phase 4):
    minimise    sum_i V_i(r_i) * r_i                       (annual interest cost)
    subject to  sum_i V_i(r_i) >= funding need             (K1)
                term volume >= min_term_share * total      (K2)
                market_i - max_spread <= r_i <= market_i + max_spread   (K3)
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from models.bank import BankProfile
from models.demand import DemandCurve

DEFAULT_GROWTH = 0.0  # A9
DEFAULT_MIN_TERM_SHARE = 0.25  # A10
DEFAULT_MAX_SPREAD = 3.0  # A11
SHORT_BUCKETS = {"1m"}  # buckets that do not count as term funding
TOLERANCE = 1e-6


@dataclass(frozen=True)
class PricingProblem:
    buckets: tuple[str, ...]
    market_rates: np.ndarray  # % per bucket
    maturing: np.ndarray  # TRY billion per bucket
    is_term: np.ndarray  # True for buckets that count as term funding
    funding_need: float  # TRY billion
    min_term_share: float
    max_spread: float
    demand: DemandCurve

    def volumes(self, rates: np.ndarray) -> np.ndarray:
        return self.maturing * self.demand.capture_ratio(np.asarray(rates) - self.market_rates)

    def annual_cost(self, rates: np.ndarray) -> float:
        """Yearly interest on the deposits collected this week, in TRY billion."""
        return float(np.dot(self.volumes(rates), rates)) / 100


@dataclass(frozen=True)
class PricingResult:
    table: pd.DataFrame  # one row per bucket
    funding_need: float
    total_volume: float
    average_rate: float
    term_share: float
    annual_cost_bn: float
    at_spread_limit: tuple[str, ...]
    feasible: bool
    message: str

    def to_dict(self) -> dict:
        """Plain Python values only, ready for JSON (API and AI layer)."""
        return {
            "buckets": [
                {key: (round(value, 4) if isinstance(value, float) else value) for key, value in row.items()}
                for row in self.table.reset_index().to_dict(orient="records")
            ],
            "funding_need_bn": round(self.funding_need, 4),
            "total_volume_bn": round(self.total_volume, 4),
            "average_rate": round(self.average_rate, 4),
            "term_share": round(self.term_share, 4),
            "annual_cost_bn": round(self.annual_cost_bn, 4),
            "at_spread_limit": list(self.at_spread_limit),
            "feasible": self.feasible,
            "message": self.message,
        }


def build_problem(
    profile: BankProfile,
    demand: DemandCurve,
    market_rates: dict[str, float],
    sector_tl_deposits_thousand: float,
    growth: float = DEFAULT_GROWTH,
    min_term_share: float = DEFAULT_MIN_TERM_SHARE,
    max_spread: float = DEFAULT_MAX_SPREAD,
) -> PricingProblem:
    """Collect everything the optimizer needs for one week."""
    names = tuple(bucket.name for bucket in profile.buckets)
    maturing = profile.weekly_maturing(sector_tl_deposits_thousand)
    maturing_array = np.array([maturing[name] for name in names])
    return PricingProblem(
        buckets=names,
        market_rates=np.array([market_rates[name] for name in names], dtype=float),
        maturing=maturing_array,
        is_term=np.array([name not in SHORT_BUCKETS for name in names]),
        funding_need=float(maturing_array.sum() * (1 + growth)),
        min_term_share=min_term_share,
        max_spread=max_spread,
        demand=demand,
    )


def optimize(problem: PricingProblem) -> PricingResult:
    """Solve the pricing problem with SLSQP, starting from the market rates."""

    def need_gap(rates):  # K1: must be >= 0
        return problem.volumes(rates).sum() - problem.funding_need

    def term_gap(rates):  # K2: must be >= 0
        volumes = problem.volumes(rates)
        return volumes[problem.is_term].sum() - problem.min_term_share * volumes.sum()

    bounds = [(m - problem.max_spread, m + problem.max_spread) for m in problem.market_rates]  # K3
    solution = minimize(
        problem.annual_cost,
        x0=problem.market_rates.copy(),
        method="SLSQP",
        bounds=bounds,
        constraints=[{"type": "ineq", "fun": need_gap}, {"type": "ineq", "fun": term_gap}],
        options={"ftol": 1e-10, "maxiter": 300},
    )

    rates = solution.x
    volumes = problem.volumes(rates)
    spreads = rates - problem.market_rates
    total = float(volumes.sum())

    # Check the constraints ourselves instead of trusting the solver's flag alone.
    violated = []
    if need_gap(rates) < -TOLERANCE:
        violated.append("funding need")
    if term_gap(rates) < -TOLERANCE:
        violated.append("minimum term share")
    feasible = not violated
    if feasible:
        message = "Funding need met at minimum cost."
    else:
        message = f"Cannot meet the {' and the '.join(violated)} within the spread limit."

    table = pd.DataFrame(
        {
            "market_rate": problem.market_rates,
            "rate": rates,
            "spread": spreads,
            "volume_bn": volumes,
        },
        index=pd.Index(problem.buckets, name="bucket"),
    )
    return PricingResult(
        table=table,
        funding_need=problem.funding_need,
        total_volume=total,
        average_rate=float(np.dot(volumes, rates) / total),
        term_share=float(volumes[problem.is_term].sum() / total),
        annual_cost_bn=problem.annual_cost(rates),
        at_spread_limit=tuple(
            name for name, spread in zip(problem.buckets, spreads)
            if abs(spread) >= problem.max_spread - 1e-3
        ),
        feasible=bool(feasible),
        message=message,
    )


def latest_inputs(weekly: pd.DataFrame, profile: BankProfile) -> tuple[pd.Timestamp, dict[str, float], float]:
    """Market rates of the latest published week and the latest sector deposits."""
    columns = [bucket.market_rate for bucket in profile.buckets]
    published = weekly.dropna(subset=columns)
    week = published.index[-1]
    rates = {bucket.name: float(published.loc[week, bucket.market_rate]) for bucket in profile.buckets}
    sector = float(weekly["sector_tl_deposits"].dropna().iloc[-1])
    return week, rates, sector


if __name__ == "__main__":
    weekly = pd.read_csv("data/weekly_market.csv", parse_dates=["week_end"], index_col="week_end")
    profile = BankProfile()
    demand = DemandCurve()
    week, market_rates, sector = latest_inputs(weekly, profile)

    for growth in [0.0, 0.10]:
        problem = build_problem(profile, demand, market_rates, sector, growth=growth)
        result = optimize(problem)
        print(f"\nWeek {week.date()}, growth target {growth:.0%}: {result.message}")
        print(result.table.round(2).to_string())
        print(
            f"Need {result.funding_need:.2f} bn, collected {result.total_volume:.2f} bn, "
            f"average rate {result.average_rate:.2f}%, term share {result.term_share:.1%}"
        )