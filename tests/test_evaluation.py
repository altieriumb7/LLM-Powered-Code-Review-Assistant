from src.evaluation import evaluate_predictions


def test_evaluation_metrics_are_computed_from_sets():
    metrics = evaluate_predictions(
        expected_categories=["hardcoded_secret", "possible_sql_injection"],
        predicted_categories=["hardcoded_secret", "suspicious_todo"],
    )

    assert metrics["true_positives"] == 1
    assert metrics["false_positives"] == 1
    assert metrics["false_negatives"] == 1
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1_score"] == 0.5
