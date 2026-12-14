"""Explanation written by a local language model (Ollama).

The model only sees the facts list, and the rules below ask it to copy numbers
exactly. Its answer is still checked by the validator (step 6.3) before anyone sees it.
"""

import argparse
import json
import os
from pathlib import Path

import requests

from ai_layer.facts import build_facts
from ai_layer.template import BUCKET_NAMES

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
TIMEOUT_SECONDS = 60

SYSTEM_PROMPT = """You explain weekly deposit pricing advice to a bank's treasury team.

Rules:
- Write in simple English (B1 level). Use short sentences. No more than 120 words.
- Use only the numbers in the FACTS. Copy them exactly as written. Do not calculate new numbers.
- For every deposit term, give the recommended rate and say if it is above, below or at the market rate.
- Say every item under WARNINGS. Do not leave any out.
- Do not add advice, opinions or information that is not in the FACTS.
- Do not start with a greeting. Do not use headings."""


class LLMError(RuntimeError):
    """The language model could not give an answer."""


def build_prompt(facts: dict) -> str:
    """The facts in short, readable lines. Spreads are given without a sign, next to their direction."""
    numbers = facts["numbers"]
    lines = [f"FACTS (week ending {facts['week_end']}):"]
    if not facts["feasible"]:
        lines.append("- No pricing plan meets all the targets this week.")
    for name, direction in facts["directions"].items():
        label = BUCKET_NAMES.get(name, name)
        rate, market = numbers[f"rate.{name}"], numbers[f"market_rate.{name}"]
        spread = abs(numbers[f"spread.{name}"])
        if direction == "at market":
            lines.append(f"- {label}: recommended {rate:.2f}%, market {market:.2f}%, at the market rate")
        else:
            lines.append(f"- {label}: recommended {rate:.2f}%, market {market:.2f}%, {spread:.2f} points {direction}")
    lines += [
        f"- Average recommended rate: {numbers['average_rate']:.2f}%",
        f"- New deposits expected: TRY {numbers['total_volume_bn']:.2f} billion",
        f"- Funding need: TRY {numbers['funding_need_bn']:.2f} billion",
        "",
        "WARNINGS:",
    ]
    lines += [f"- {warning}" for warning in facts["warnings"]] or ["- None"]
    return "\n".join(lines)


def ask_ollama(system: str, prompt: str, model: str = OLLAMA_MODEL, url: str = OLLAMA_URL) -> str:
    """Send one question to the local Ollama server and return its answer."""
    try:
        response = requests.post(
            f"{url}/api/chat",
            json={
                "model": model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0},
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise LLMError(f"Ollama did not answer at {url}.") from error

    text = response.json().get("message", {}).get("content", "").strip()
    if not text:
        raise LLMError("Ollama returned an empty answer.")
    return text


def write_llm(facts: dict, model: str = OLLAMA_MODEL) -> str:
    """An explanation written by the language model. May contain mistakes: validate it before use."""
    return ask_ollama(SYSTEM_PROMPT, build_prompt(facts), model=model)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the local language model to explain a saved package.")
    parser.add_argument("package", type=Path, help="JSON file written by models.recommend --output")
    parser.add_argument("--model", default=OLLAMA_MODEL)
    parser.add_argument("--show-prompt", action="store_true", help="also print what the model receives")
    args = parser.parse_args()

    facts = build_facts(json.loads(args.package.read_text(encoding="utf-8")))
    if args.show_prompt:
        print(build_prompt(facts), end="\n\n---\n\n")
    print(write_llm(facts, model=args.model))


if __name__ == "__main__":
    main()