"""Compatibility CLI entrypoint for config-driven runs."""

from __future__ import annotations

import argparse
import json
import sys

from .runner import run_from_config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a red-team style diff review from YAML config.")
    parser.add_argument("--config", default="evals/config.yaml", help="Path to YAML config.")
    parser.add_argument("--llm", action="store_true", help="Force-enable optional LLM-assisted review.")
    args = parser.parse_args(argv)

    output = run_from_config(args.config, include_llm_override=True if args.llm else None)
    sys.stdout.write(json.dumps(output, sort_keys=True))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
