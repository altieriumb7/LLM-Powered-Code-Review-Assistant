"""Generate deterministic demo benchmark artifacts."""

from __future__ import annotations

import argparse
import json
import sys

from .benchmark import write_demo_benchmark_artifacts
from .config import load_runtime_settings


def main(argv: list[str] | None = None) -> int:
    settings = load_runtime_settings()
    parser = argparse.ArgumentParser(description="Generate demo benchmark artifacts.")
    parser.add_argument(
        "--output",
        default=f"{settings.reports_dir}/demo_benchmark",
        help="Output directory for generated benchmark artifacts.",
    )
    args = parser.parse_args(argv)

    artifacts = write_demo_benchmark_artifacts(args.output)
    sys.stdout.write(json.dumps({"artifacts": artifacts}, sort_keys=True))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
