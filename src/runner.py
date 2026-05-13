"""Config-driven runner for diff review tasks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import load_yaml_config, resolve_repo_path
from .review_diff import review_file


def run_from_config(
    config_path: str | Path,
    include_llm_override: bool | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    config = load_yaml_config(config_path)
    diff_file = config.get("diff_file", "examples/sample.diff")
    include_llm = bool(config.get("include_llm", False))
    if include_llm_override is not None:
        include_llm = include_llm_override

    output = review_file(resolve_repo_path(diff_file), include_llm=include_llm, llm_api_key=api_key)
    output["runner"] = {
        "config_path": str(resolve_repo_path(config_path)),
        "diff_file": str(resolve_repo_path(diff_file)),
        "include_llm": include_llm,
    }

    output_path = config.get("output_path")
    if output_path:
        resolved_output = resolve_repo_path(output_path)
        resolved_output.parent.mkdir(parents=True, exist_ok=True)
        resolved_output.write_text(json.dumps(output, indent=2), encoding="utf-8")
        output["runner"]["output_path"] = str(resolved_output)

    return output
