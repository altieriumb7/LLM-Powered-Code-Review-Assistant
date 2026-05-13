from src.rules import review_diff_text


def test_missing_input_validation_does_not_use_next_file_context():
    diff_text = """diff --git a/api/a.py b/api/a.py
--- a/api/a.py
+++ b/api/a.py
@@ -1 +1,2 @@
+value = request.args.get("value")
diff --git a/api/b.py b/api/b.py
--- a/api/b.py
+++ b/api/b.py
@@ -1 +1,2 @@
+# validate in another file
+ok = True
"""

    result = review_diff_text(diff_text)
    categories = {issue.category for issue in result.issues}

    assert "missing_input_validation" in categories
