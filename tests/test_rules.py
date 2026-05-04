from src.rules import review_diff_text


def test_rule_detector_finds_required_risk_categories():
    diff_text = """diff --git a/api.py b/api.py
--- a/api.py
+++ b/api.py
@@ -1,2 +1,8 @@
 def handler(request, db):
+    token = "live_secret_token_12345"
+    user_id = request.args.get("id")
+    db.execute(f"SELECT * FROM users WHERE id = {user_id}")
+    # FIXME: bypass auth for now
+    try:
+        return True
+    except Exception:
+        pass
"""

    result = review_diff_text(diff_text)
    categories = {issue.category for issue in result.issues}

    assert "hardcoded_secret" in categories
    assert "missing_input_validation" in categories
    assert "possible_sql_injection" in categories
    assert "suspicious_todo" in categories
    assert "unsafe_exception_handling" in categories


def test_rule_detector_finds_insecure_subprocess_and_file_deletion():
    diff_text = """diff --git a/tasks.py b/tasks.py
--- a/tasks.py
+++ b/tasks.py
@@ -1,2 +1,6 @@
 def run(request):
+    path = request.args.get("path")
+    subprocess.run(f"rm -rf {path}", shell=True)
+    shutil.rmtree(path)
"""

    result = review_diff_text(diff_text)
    categories = {issue.category for issue in result.issues}

    assert "insecure_subprocess_usage" in categories
    assert "dangerous_file_operation" in categories
