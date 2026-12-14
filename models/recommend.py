"""Weekly pricing recommendation: market estimate + optimizer + sensitivity in one package.

The result is a plain dictionary (JSON-ready). The API (Phase 5) serves it and the
AI layer (Phase 6) explains it.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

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

WEEKLY_PATH = Path("data") / "weekly_market.csv"
STEEPNESS_BASE = 0.8  # A8
STEEPNESS_RANGE = (0.4, 1.6)  # sensitivity check, see notebook 06


def estimate_market_rates(weekly: pd.DataFrame, profile: BankProfile) -> tuple[pd.Timestamp, dict]:
    """Market rate per bucket for the latest week: the published value, or a nowcast."""
    week = weekly.index[-1]
    estimates = {}
    for bucket in profile.buckets:
        published = weekly.loc[week, bucket.market_rate]
        if pd.notna(published):
            estimates[bucket.name] = {"rate": round(float(published), 4), "source": "published"}
        else:
            model = passthrough.fit(weekly, target=bucket.market_rate)
            _, value = passthrough.nowcast(model, weekly)
            estimates[bucket.name] = {
                "rate": round(value, 4),
                "source": "nowcast",
                "model_r_squared": round(model.r_squared, 2),
            }
    return week, estimates


def _spread_ranges(results: dict[float, PricingResult]) -> dict:
    spreads = pd.DataFrame({steepness: result.table["spread"] for steepness, result in results.items()})
    return {
        bucket: {"min": round(float(row.min()), 4), "max": round(float(row.max()), 4)}
        for bucket, row in spreads.iterrows()
    }


def _warnings(estimates: dict, base: PricingResult, results: dict[float, PricingResult]) -> list[str]:
    warnings = []
    if not base.feasible:
        warnings.append(base.message)
    if base.at_spread_limit:
        warnings.append(f"Spread limit reached for: {', '.join(base.at_spread_limit)}.")

    estimated = [name for name, estimate in estimates.items() if estimate["source"] == "nowcast"]
    if estimated:
        warnings.append(
            f"Market rates for {', '.join(estimated)} are model estimates; EVDS has not published them yet."
        )

    spreads = pd.DataFrame({steepness: result.table["spread"] for steepness, result in results.items()})
    unclear = [bucket for bucket, row in spreads.iterrows() if row.min() < 0 < row.max()]
    if unclear:
        warnings.append(f"Direction of the advice depends on the demand assumption for: {', '.join(unclear)}.")
    return warnings


def recommend(
    weekly: pd.DataFrame,
    growth: float = DEFAULT_GROWTH,
    min_term_share: float = DEFAULT_MIN_TERM_SHARE,
    max_spread: float = DEFAULT_MAX_SPREAD,
    profile: BankProfile | None = None,
) -> dict:
    """Build this week's recommendation package."""
    profile = profile or BankProfile()
    week, estimates = estimate_market_rates(weekly, profile)
    market_rates = {name: estimate["rate"] for name, estimate in estimates.items()}
    sector = float(weekly["sector_tl_deposits"].dropna().iloc[-1])

    results = {}
    for steepness in (STEEPNESS_BASE, *STEEPNESS_RANGE):
        demand = DemandCurve(steepness=steepness)
        problem = build_problem(profile, demand, market_rates, sector, growth, min_term_share, max_spread)
        results[steepness] = optimize(problem)
    base = results[STEEPNESS_BASE]

    latest, previous = weekly.iloc[-1], weekly.iloc[-2]
    return {
        "week_end": str(week.date()),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "market": {
            "funding_cost": round(float(latest["funding_cost"]), 4),
            "funding_cost_change": round(float(latest["funding_cost"] - previous["funding_cost"]), 4),
            "policy_rate": round(float(latest["policy_rate"]), 4),
            "tlref": round(float(latest["tlref"]), 4),
            "deposit_rates": estimates,
        },
        "settings": {
            "growth": growth,
            "min_term_share": min_term_share,
            "max_spread": max_spread,
            "steepness": STEEPNESS_BASE,
        },
        "recommendation": base.to_dict(),
        "sensitivity": {
            "steepness_values": [STEEPNESS_BASE, *STEEPNESS_RANGE],
            "spread_range": _spread_ranges(results),
        },
        "warnings": _warnings(estimates, base, results),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Print this week's deposit pricing recommendation.")
    parser.add_argument("--growth", type=float, default=DEFAULT_GROWTH)
    parser.add_argument("--min-term-share", type=float, default=DEFAULT_MIN_TERM_SHARE)
    parser.add_argument("--output", type=Path, help="also save the package to this JSON file")
    args = parser.parse_args()

    weekly = pd.read_csv(WEEKLY_PATH, parse_dates=["week_end"], index_col="week_end")
    package = recommend(weekly, growth=args.growth, min_term_share=args.min_term_share)
    text = json.dumps(package, indent=2, ensure_ascii=False)
    print(text)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()