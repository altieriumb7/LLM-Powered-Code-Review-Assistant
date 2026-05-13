"""Command-line entry point for reviewing unified diffs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .evaluation import evaluate_dataset
from .llm_review import review_diff_with_llm
from .rules import review_diff_text


def review_file(path: str | Path, include_llm: bool = False, llm_api_key: str | None = None) -> dict[str, Any]:
    diff_text = Path(path).read_text(encoding="utf-8")
    rule_result = review_diff_text(diff_text).to_dict()
    output: dict[str, Any] = {"rule_based": rule_result}
    if include_llm:
        output["llm_assisted"] = review_diff_with_llm(diff_text, api_key=llm_api_key)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review a git diff for likely code issues.")
    parser.add_argument("--file", help="Path to a unified diff or PR patch file.")
    parser.add_argument("--llm", action="store_true", help="Also run optional LLM-assisted review.")
    parser.add_argument("--evaluate", action="store_true", help="Evaluate rules on the included dataset.")
    parser.add_argument("--dataset", help="Optional dataset JSON path for --evaluate.")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    args = parser.parse_args(argv)

    exit_code = 0
    if args.evaluate:
        output = evaluate_dataset(args.dataset)
    elif args.file:
        try:
            output = review_file(args.file, include_llm=args.llm)
        except FileNotFoundError:
            output = {"error": f"Diff file not found: {args.file}"}
            exit_code = 2
        except UnicodeDecodeError:
            output = {"error": f"Diff file is not valid UTF-8: {args.file}"}
            exit_code = 2
        except OSError as exc:
            output = {"error": f"Failed to read diff file: {exc}"}
            exit_code = 2
    else:
        parser.error("Provide --file or --evaluate.")

    indent = 2 if args.pretty else None
    sys.stdout.write(json.dumps(output, indent=indent, sort_keys=True))
    sys.stdout.write("\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
