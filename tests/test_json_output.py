import json

from src.rules import review_diff_text


def test_review_result_serializes_to_structured_json():
    diff_text = """diff --git a/config.py b/config.py
--- a/config.py
+++ b/config.py
@@ -1 +1,2 @@
+password = "prod_password_12345"
"""

    payload = review_diff_text(diff_text).to_dict()
    encoded = json.dumps(payload)
    decoded = json.loads(encoded)

    assert decoded["mode"] == "rule-based"
    assert decoded["summary"]["issue_count"] == 1
    assert decoded["issues"][0]["category"] == "hardcoded_secret"
    assert {"risk_level", "explanation", "suggested_fix"} <= set(decoded["issues"][0])
