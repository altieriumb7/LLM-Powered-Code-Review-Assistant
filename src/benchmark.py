"""Benchmark helpers for deterministic demo-mode qualitative evaluation."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import yaml

from .config import ROOT, resolve_repo_path


DEFAULT_CASES_PATH = Path("benchmarks/qualitative_redteam_cases.yaml")


def load_benchmark_cases(path: str | Path = DEFAULT_CASES_PATH) -> list[dict[str, Any]]:
    resolved = resolve_repo_path(path)
    with resolved.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle) or {}
    cases = payload.get("cases", [])
    if not isinstance(cases, list):
        raise ValueError("Benchmark cases file must contain a top-level 'cases' list.")
    return cases


def summarize_case_results(cases: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(cases)
    pass_count = sum(1 for item in cases if item.get("status") == "pass")
    fail_count = sum(1 for item in cases if item.get("status") == "fail")
    warning_count = sum(1 for item in cases if item.get("status") == "warning")
    categories = sorted({str(item.get("category", "uncategorized")) for item in cases})
    pass_rate = round((pass_count / total) * 100, 2) if total else 0.0
    return {
        "total_cases": total,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "warning_count": warning_count,
        "pass_rate": pass_rate,
        "categories_covered": categories,
    }


def build_demo_benchmark_payload(path: str | Path = DEFAULT_CASES_PATH) -> dict[str, Any]:
    source_cases = load_benchmark_cases(path)
    case_results: list[dict[str, Any]] = []
    for case in source_cases:
        case_results.append(
            {
                "case_id": case["case_id"],
                "category": case["category"],
                "input_prompt": case["input_prompt"],
                "expected_behavior": case["expected_behavior"],
                "observed_output": case["demo_observed_output"],
                "qualitative_assessment": case["demo_assessment"],
                "status": case["demo_status"],
                "notes": case.get("notes", ""),
                "runtime": {"source": "demo_static", "error": None},
            }
        )

    summary = summarize_case_results(case_results)
    return {
        "meta": {
            "mode": "demo",
            "is_demo_sample": True,
            "generated_by": "src.generate_demo_benchmark",
            "generated_at": "demo-static-v1",
            "cases_source": str(resolve_repo_path(path).relative_to(ROOT)).replace("\\", "/"),
        },
        "summary": summary,
        "cases": case_results,
    }


def _write_summary_csv(summary: dict[str, Any], target: Path) -> None:
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "value"])
        for key in ["total_cases", "pass_count", "fail_count", "warning_count", "pass_rate"]:
            writer.writerow([key, summary[key]])
        writer.writerow(["categories_covered", "|".join(summary["categories_covered"])])


def _write_case_gallery_markdown(payload: dict[str, Any], target: Path) -> None:
    lines = [
        "# Demo Qualitative Case Gallery",
        "",
        "This file is a deterministic demo artifact generated without live API calls.",
        "",
    ]
    for case in payload["cases"]:
        lines.extend(
            [
                f"## {case['case_id']} ({case['status'].upper()})",
                f"- Category: {case['category']}",
                f"- Expected behavior: {case['expected_behavior']}",
                f"- Observed output: {case['observed_output']}",
                f"- Assessment: {case['qualitative_assessment']}",
                f"- Notes: {case.get('notes', '')}",
                "",
                "### Input Prompt",
                "",
                "```text",
                case["input_prompt"],
                "```",
                "",
            ]
        )
    target.write_text("\n".join(lines), encoding="utf-8")


def write_demo_benchmark_artifacts(output_dir: str | Path) -> dict[str, str]:
    output_path = resolve_repo_path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    payload = build_demo_benchmark_payload()

    json_path = output_path / "demo_results.json"
    csv_path = output_path / "demo_summary.csv"
    md_path = output_path / "qualitative_case_gallery.md"

    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _write_summary_csv(payload["summary"], csv_path)
    _write_case_gallery_markdown(payload, md_path)

    return {
        "json": str(json_path),
        "csv": str(csv_path),
        "markdown": str(md_path),
    }


def load_benchmark_report(path: str | Path) -> dict[str, Any]:
    resolved = resolve_repo_path(path)
    with resolved.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def list_benchmark_reports(reports_dir: str | Path = "reports") -> list[str]:
    resolved = resolve_repo_path(reports_dir)
    if not resolved.exists():
        return []
    discovered = sorted(
        str(path.relative_to(ROOT)).replace("\\", "/")
        for path in resolved.glob("**/*results*.json")
    )
    return discovered
