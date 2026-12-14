"""Plain-English explanation built from the facts, without a language model.

This text is always correct, because every number comes straight from the facts.
It is used as the demo mode, in CI, and as the safe fallback when the language
model's answer fails the validator (step 6.3).
"""

import argparse
import json
from pathlib import Path

from ai_layer.facts import build_facts

BUCKET_NAMES = {"1m": "1-month", "3m": "3-month", "6m": "6-month", "1y": "1-year"}


def _bucket_line(name: str, numbers: dict, direction: str) -> str:
    rate = numbers[f"rate.{name}"]
    spread = abs(numbers[f"spread.{name}"])
    label = BUCKET_NAMES.get(name, name)
    if direction == "at market":
        return f"- {label}: {rate:.2f}% (at the market rate)"
    return f"- {label}: {rate:.2f}% ({spread:.2f} points {direction})"


def write_template(facts: dict) -> str:
    """A short explanation in simple English."""
    numbers = facts["numbers"]
    buckets = list(facts["directions"])
    lines = [f"Deposit pricing for the week ending {facts['week_end']}.", ""]

    if not facts["feasible"]:
        lines += ["No pricing plan meets all the targets this week. See the warnings below.", ""]

    lines.append("Recommended rates:")
    lines += [_bucket_line(name, numbers, facts["directions"][name]) for name in buckets]
    lines += [
        "",
        f"The average rate is {numbers['average_rate']:.2f}%. "
        f"These rates should bring in TRY {numbers['total_volume_bn']:.2f} billion "
        f"against a funding need of TRY {numbers['funding_need_bn']:.2f} billion.",
        f"Deposits longer than one month make up {numbers['term_share_pct']:g}% of the new money.",
        "",
        "How sure is this advice? If customers react more or less strongly to our rates, "
        "the distance from the market could be:",
    ]
    for name in buckets:
        low, high = numbers[f"spread_min.{name}"], numbers[f"spread_max.{name}"]
        lines.append(f"- {BUCKET_NAMES.get(name, name)}: from {low:+.2f} to {high:+.2f} points")

    if facts["warnings"]:
        lines += ["", "Warnings:"]
        lines += [f"- {warning}" for warning in facts["warnings"]]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Explain a saved recommendation package in plain English.")
    parser.add_argument("package", type=Path, help="JSON file written by models.recommend --output")
    args = parser.parse_args()

    package = json.loads(args.package.read_text(encoding="utf-8"))
    print(write_template(build_facts(package)))


if __name__ == "__main__":
    main()