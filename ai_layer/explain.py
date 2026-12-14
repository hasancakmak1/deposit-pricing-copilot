"""One explanation per recommendation: the language model's text if it passes the validator,
otherwise the template text. Numbers shown to the user are always checked."""

import argparse
import json
from pathlib import Path

from ai_layer.facts import build_facts
from ai_layer.llm import OLLAMA_MODEL, LLMError, write_llm
from ai_layer.template import write_template
from ai_layer.validator import validate


def explain(package: dict, use_llm: bool = True, model: str = OLLAMA_MODEL) -> dict:
    """Explanation of a recommendation package, with a record of how it was made."""
    facts = build_facts(package)
    result = {
        "week_end": facts["week_end"],
        "source": "template",
        "text": write_template(facts),
        "model": None,
        "note": "",
        "problems": [],
        "rejected_text": None,
        "warnings": facts["warnings"],
    }
    if not use_llm:
        result["note"] = "The language model was not used."
        return result

    result["model"] = model
    try:
        answer = write_llm(facts, model=model)
    except LLMError as error:
        result["note"] = f"The language model is not available, so the template text is shown. ({error})"
        return result

    check = validate(answer, facts)
    if check.passed:
        result.update(source="llm", text=answer, note="Written by the language model and checked by the validator.")
    else:
        result.update(
            note="The language model's text failed the validator, so the template text is shown.",
            problems=list(check.problems),
            rejected_text=answer,
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Explain a saved recommendation package.")
    parser.add_argument("package", type=Path, help="JSON file written by models.recommend --output")
    parser.add_argument("--no-llm", action="store_true", help="use the template text only")
    args = parser.parse_args()

    result = explain(json.loads(args.package.read_text(encoding="utf-8")), use_llm=not args.no_llm)
    print(f"Source: {result['source']}\nNote: {result['note']}")
    for problem in result["problems"]:
        print(f"Problem: {problem}")
    print("\n" + result["text"])


if __name__ == "__main__":
    main()