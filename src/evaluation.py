"""Evaluation helpers for the included artificial PR-diff dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .rules import review_diff_text


ROOT = Path(__file__).resolve().parents[1]


def evaluate_predictions(
    expected_categories: list[str],
    predicted_categories: list[str],
) -> dict[str, float | int]:
    expected = set(expected_categories)
    predicted = set(predicted_categories)

    true_positives = len(expected & predicted)
    false_positives = len(predicted - expected)
    false_negatives = len(expected - predicted)

    precision = true_positives / (true_positives + false_positives) if predicted else 0.0
    recall = true_positives / (true_positives + false_negatives) if expected else 0.0
    f1_score = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1_score, 4),
    }


def load_dataset(dataset_path: str | Path | None = None) -> list[dict[str, Any]]:
    path = Path(dataset_path) if dataset_path else ROOT / "data" / "evaluation_dataset.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def evaluate_dataset(dataset_path: str | Path | None = None) -> dict[str, Any]:
    rows = load_dataset(dataset_path)
    totals = {
        "true_positives": 0,
        "false_positives": 0,
        "false_negatives": 0,
    }
    per_example: list[dict[str, Any]] = []

    for row in rows:
        diff_path = ROOT / row["diff_path"]
        diff_text = diff_path.read_text(encoding="utf-8")
        result = review_diff_text(diff_text)
        predicted_categories = sorted({issue.category for issue in result.issues})
        expected_categories = sorted(row["expected_categories"])
        metrics = evaluate_predictions(expected_categories, predicted_categories)

        for key in totals:
            totals[key] += int(metrics[key])

        per_example.append(
            {
                "id": row["id"],
                "diff_path": row["diff_path"],
                "expected_categories": expected_categories,
                "predicted_categories": predicted_categories,
                "metrics": metrics,
            }
        )

    precision = (
        totals["true_positives"] / (totals["true_positives"] + totals["false_positives"])
        if totals["true_positives"] + totals["false_positives"]
        else 0.0
    )
    recall = (
        totals["true_positives"] / (totals["true_positives"] + totals["false_negatives"])
        if totals["true_positives"] + totals["false_negatives"]
        else 0.0
    )
    f1_score = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    return {
        "dataset_size": len(rows),
        "aggregate": {
            **totals,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1_score, 4),
        },
        "per_example": per_example,
    }
