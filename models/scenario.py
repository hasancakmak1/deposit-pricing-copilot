"""What-if analysis: a permanent change in the CBRT funding cost.

For every bucket, the pass-through model (Phase 2) gives the expected path of the
market deposit rate. The optimizer (Phase 4) is then run on today's market rates and
on the rates expected at the end of the horizon, so the two recommendations can be
compared. Everything except the funding cost is assumed to stay the same.
"""

import argparse
import json

import pandas as pd

from models import passthrough
from models.bank import BankProfile
from models.demand import DemandCurve
from models.optimizer import (
    DEFAULT_GROWTH,
    DEFAULT_MAX_SPREAD,
    DEFAULT_MIN_TERM_SHARE,
    PricingResult,
    build_problem,
    optimize,
)
from models.recommend import WEEKLY_PATH, estimate_market_rates

DEFAULT_WEEKS = 8
WEAK_FIT = 0.20  # below this R², a bucket's path is only a rough guide


def market_changes(weekly: pd.DataFrame, shock: float, weeks: int, profile: BankProfile) -> tuple[pd.DataFrame, dict]:
    """Expected change of each bucket's market rate in weeks 0..`weeks`, and each model's R²."""
    changes, r_squared = {}, {}
    for bucket in profile.buckets:
        model = passthrough.fit(weekly, target=bucket.market_rate)
        changes[bucket.name] = model.scenario(shock, weeks)
        r_squared[bucket.name] = round(model.r_squared, 2)
    return pd.DataFrame(changes), r_squared


def _snapshot(market_rates: dict[str, float], result: PricingResult) -> dict:
    return {
        "market_rates": {name: round(rate, 4) for name, rate in market_rates.items()},
        "recommended_rates": {name: round(float(rate), 4) for name, rate in result.table["rate"].items()},
        "average_rate": round(result.average_rate, 4),
        "feasible": result.feasible,
    }


def run_scenario(
    weekly: pd.DataFrame,
    shock: float,
    weeks: int = DEFAULT_WEEKS,
    growth: float = DEFAULT_GROWTH,
    min_term_share: float = DEFAULT_MIN_TERM_SHARE,
    max_spread: float = DEFAULT_MAX_SPREAD,
    profile: BankProfile | None = None,
) -> dict:
    """Market paths after the shock and the recommendation today vs. at the end of the horizon."""
    profile = profile or BankProfile()
    week, estimates = estimate_market_rates(weekly, profile)
    today = {name: estimate["rate"] for name, estimate in estimates.items()}
    changes, r_squared = market_changes(weekly, shock, weeks, profile)
    path = changes + pd.Series(today)
    after = {name: float(path[name].iloc[-1]) for name in path.columns}

    sector = float(weekly["sector_tl_deposits"].dropna().iloc[-1])
    results = {}
    for label, rates in (("today", today), ("after", after)):
        problem = build_problem(profile, DemandCurve(), rates, sector, growth, min_term_share, max_spread)
        results[label] = optimize(problem)

    warnings = []
    weak = [name for name, value in r_squared.items() if value < WEAK_FIT]
    if weak:
        warnings.append(
            f"The pass-through model explains little of the weekly moves for {', '.join(weak)} "
            f"(R² below {WEAK_FIT}); treat their paths as rough."
        )
    for label, result in results.items():
        if not result.feasible:
            warnings.append(f"{label.capitalize()}: {result.message}")

    return {
        "week_end": str(week.date()),
        "shock": shock,
        "weeks": weeks,
        "model_r_squared": r_squared,
        "market_path": [
            {"week": int(index), "rates": {name: round(float(rate), 4) for name, rate in row.items()}}
            for index, row in path.iterrows()
        ],
        "today": _snapshot(today, results["today"]),
        "after": _snapshot(after, results["after"]),
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="What happens if the CBRT funding cost changes?")
    parser.add_argument("shock", type=float, help="permanent change in points, e.g. -1 for a 100 bp cut")
    parser.add_argument("--weeks", type=int, default=DEFAULT_WEEKS)
    args = parser.parse_args()

    weekly = pd.read_csv(WEEKLY_PATH, parse_dates=["week_end"], index_col="week_end")
    print(json.dumps(run_scenario(weekly, args.shock, weeks=args.weeks), indent=2))


if __name__ == "__main__":
    main()