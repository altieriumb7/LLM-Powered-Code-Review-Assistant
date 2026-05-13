import json
from pathlib import Path

from src.benchmark import (
    build_demo_benchmark_payload,
    load_benchmark_cases,
    summarize_case_results,
    write_demo_benchmark_artifacts,
)


def test_benchmark_cases_load_correctly():
    cases = load_benchmark_cases()
    assert cases
    assert all("case_id" in item for item in cases)


def test_demo_benchmark_generation_is_deterministic():
    payload_one = build_demo_benchmark_payload()
    payload_two = build_demo_benchmark_payload()
    assert payload_one == payload_two


def test_summary_metrics_computed_correctly():
    sample = [
        {"status": "pass", "category": "a"},
        {"status": "warning", "category": "a"},
        {"status": "fail", "category": "b"},
    ]
    summary = summarize_case_results(sample)
    assert summary["total_cases"] == 3
    assert summary["pass_count"] == 1
    assert summary["warning_count"] == 1
    assert summary["fail_count"] == 1
    assert summary["pass_rate"] == round((1 / 3) * 100, 2)


def test_reports_written_to_configured_dir(tmp_path: Path):
    output = tmp_path / "demo_benchmark"
    artifacts = write_demo_benchmark_artifacts(output)
    for path in artifacts.values():
        assert Path(path).exists()

    payload = json.loads(Path(artifacts["json"]).read_text(encoding="utf-8"))
    assert payload["meta"]["is_demo_sample"] is True
