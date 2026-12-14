"""Check a language model's explanation against the facts before anyone sees it.

Three checks, all strict. A false alarm only means the safe template text is shown
instead, so it is better to reject a good answer than to accept a wrong one.
  1. Every number in the text must be one of the facts.
  2. Every recommended rate must be there, with the right direction (above/below/at market).
  3. Every warning must be mentioned.
"""

import math
import re
from dataclasses import dataclass

from ai_layer.template import BUCKET_NAMES

TOLERANCE = 0.001  # numbers must be copied exactly (to two decimals)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
TERM = re.compile(r"\b\d+\s*-?\s*(?:months?|years?|m|y)\b", re.IGNORECASE)  # "1-month", "3m", "1 year"
NUMBER = re.compile(r"\d+(?:\.\d+)?")
WORD = re.compile(r"[a-z]+")
# Words too common in this domain to show that a warning was mentioned.
COMMON_WORDS = {"market", "rates", "deposit", "deposits", "points", "month", "months", "these", "their", "there",
                "which", "about", "would", "could", "should", "within", "after", "before"}


@dataclass(frozen=True)
class ValidationResult:
    problems: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.problems


def _allowed_numbers(facts: dict) -> list[float]:
    allowed = [abs(value) for value in facts["numbers"].values()]
    allowed += [float(part) for part in facts["week_end"].split("-")]  # e.g. "December 11, 2026"
    return allowed


def check_numbers(text: str, facts: dict) -> list[str]:
    cleaned = TERM.sub(" ", DATE.sub(" ", text))
    allowed = _allowed_numbers(facts)
    problems = []
    for match in NUMBER.findall(cleaned):
        value = float(match)
        if not any(math.isclose(value, fact, abs_tol=TOLERANCE) for fact in allowed):
            problems.append(f"The number {match} is not in the facts.")
    return problems


def check_rates_and_directions(text: str, facts: dict) -> list[str]:
    numbers = facts["numbers"]
    rates = {name: f"{numbers[f'rate.{name}']:.2f}" for name in facts["directions"]}
    positions = {name: text.find(rate) for name, rate in rates.items()}
    starts = sorted(position for position in positions.values() if position >= 0)

    problems = []
    for name, expected in facts["directions"].items():
        label = BUCKET_NAMES.get(name, name)
        start = positions[name]
        if start < 0:
            problems.append(f"The {label} rate {rates[name]}% is missing.")
            continue
        # The part of the text that talks about this rate: up to the next rate or the end of the line.
        end = min([p for p in starts if p > start] + [len(text)])
        line_end = text.find("\n", start)
        segment = text[start : line_end if 0 <= line_end < end else end].lower()

        said_above, said_below = "above" in segment, "below" in segment
        if expected == "above market":
            ok = said_above and not said_below
        elif expected == "below market":
            ok = said_below and not said_above
        else:
            ok = not said_above and not said_below
        if not ok:
            problems.append(f"The direction for the {label} rate should be '{expected}'.")
    return problems


def _key_words(sentence: str) -> set[str]:
    """Longer, less common words, cut to their first five letters ('estimates' and 'estimated' match)."""
    return {word[:5] for word in WORD.findall(sentence.lower()) if len(word) >= 5 and word not in COMMON_WORDS}


def check_warnings(text: str, facts: dict) -> list[str]:
    said = _key_words(text)
    problems = []
    for warning in facts["warnings"]:
        needed = _key_words(warning)
        if needed and len(needed & said) < math.ceil(len(needed) / 2):
            problems.append(f"A warning is missing: {warning}")
    return problems


def validate(text: str, facts: dict) -> ValidationResult:
    problems = check_numbers(text, facts) + check_rates_and_directions(text, facts) + check_warnings(text, facts)
    return ValidationResult(tuple(problems))