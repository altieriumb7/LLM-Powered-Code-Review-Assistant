from src.diff_parser import parse_unified_diff


def test_parse_unified_diff_tracks_added_line_numbers():
    diff_text = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,2 +1,3 @@
 print("old")
+print("new")
 print("done")
"""

    patches = parse_unified_diff(diff_text)

    assert len(patches) == 1
    assert patches[0].file_path == "app.py"
    added = patches[0].added_lines()
    assert len(added) == 1
    assert added[0].content == 'print("new")'
    assert added[0].new_lineno == 2
