"""Turn a recommendation package into the facts the AI layer may talk about.

The language model never sees the raw package. It gets this short, rounded list,
and the validator (step 6.3) checks every number in its answer against the same list.
"""

import argparse
import json
from pathlib import Path

DECIMALS = 2
AT_MARKET = 0.05  # spreads within ±0.05 points count as "at market"


def _direction(spread: float) -> str:
    if spread > AT_MARKET:
        return "above market"
    if spread < -AT_MARKET:
        return "below market"
    return "at market"


def build_facts(package: dict) -> dict:
    """Numbers (rounded as a person would say them), directions per bucket, and warnings."""
    market = package["market"]
    settings = package["settings"]
    recommendation = package["recommendation"]
    spread_range = package["sensitivity"]["spread_range"]

    numbers = {
        "funding_cost": market["funding_cost"],
        "funding_cost_change": market["funding_cost_change"],
        "policy_rate": market["policy_rate"],
        "tlref": market["tlref"],
        "average_rate": recommendation["average_rate"],
        "term_share_pct": recommendation["term_share"] * 100,
        "funding_need_bn": recommendation["funding_need_bn"],
        "total_volume_bn": recommendation["total_volume_bn"],
        "annual_cost_bn": recommendation["annual_cost_bn"],
        "growth_pct": settings["growth"] * 100,
        "min_term_share_pct": settings["min_term_share"] * 100,
        "max_spread": settings["max_spread"],
    }
    directions = {}
    for row in recommendation["buckets"]:
        name = row["bucket"]
        numbers[f"market_rate.{name}"] = row["market_rate"]
        numbers[f"rate.{name}"] = row["rate"]
        numbers[f"spread.{name}"] = row["spread"]
        numbers[f"volume_bn.{name}"] = row["volume_bn"]
        numbers[f"spread_min.{name}"] = spread_range[name]["min"]
        numbers[f"spread_max.{name}"] = spread_range[name]["max"]
        directions[name] = _direction(row["spread"])

    estimated = [name for name, rate in market["deposit_rates"].items() if rate["source"] == "nowcast"]
    return {
        "week_end": package["week_end"],
        "feasible": recommendation["feasible"],
        "numbers": {key: round(float(value), DECIMALS) for key, value in numbers.items()},
        "directions": directions,
        "estimated_buckets": estimated,
        "warnings": list(package["warnings"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the facts of a saved recommendation package.")
    parser.add_argument("package", type=Path, help="JSON file written by models.recommend --output")
    args = parser.parse_args()

    package = json.loads(args.package.read_text(encoding="utf-8"))
    print(json.dumps(build_facts(package), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()