"""Unified diff parser used by the rule and LLM review paths."""

from __future__ import annotations

import re

from .models import DiffLine, FilePatch


HUNK_RE = re.compile(
    r"^@@ -(?P<old_start>\d+)(?:,(?P<old_count>\d+))? "
    r"\+(?P<new_start>\d+)(?:,(?P<new_count>\d+))? @@"
)


def _clean_diff_path(raw_path: str) -> str:
    path = raw_path.strip()
    if path == "/dev/null":
        return path
    if path.startswith("a/") or path.startswith("b/"):
        return path[2:]
    return path


def parse_unified_diff(diff_text: str) -> list[FilePatch]:
    """Parse a git-style unified diff into file patches and changed lines."""

    patches: list[FilePatch] = []
    current: FilePatch | None = None
    old_lineno: int | None = None
    new_lineno: int | None = None

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            parts = raw_line.split()
            old_path = _clean_diff_path(parts[2]) if len(parts) > 2 else "unknown"
            new_path = _clean_diff_path(parts[3]) if len(parts) > 3 else old_path
            current = FilePatch(old_path=old_path, new_path=new_path)
            patches.append(current)
            old_lineno = None
            new_lineno = None
            continue

        if raw_line.startswith("--- "):
            if current is None:
                current = FilePatch(old_path="unknown", new_path="unknown")
                patches.append(current)
            current.old_path = _clean_diff_path(raw_line[4:])
            continue

        if raw_line.startswith("+++ "):
            if current is None:
                current = FilePatch(old_path="unknown", new_path="unknown")
                patches.append(current)
            current.new_path = _clean_diff_path(raw_line[4:])
            continue

        hunk_match = HUNK_RE.match(raw_line)
        if hunk_match:
            old_lineno = int(hunk_match.group("old_start"))
            new_lineno = int(hunk_match.group("new_start"))
            continue

        if current is None or old_lineno is None or new_lineno is None:
            continue

        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            current.lines.append(
                DiffLine(
                    file_path=current.file_path,
                    content=raw_line[1:],
                    kind="added",
                    old_lineno=None,
                    new_lineno=new_lineno,
                )
            )
            new_lineno += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            current.lines.append(
                DiffLine(
                    file_path=current.file_path,
                    content=raw_line[1:],
                    kind="removed",
                    old_lineno=old_lineno,
                    new_lineno=None,
                )
            )
            old_lineno += 1
        else:
            content = raw_line[1:] if raw_line.startswith(" ") else raw_line
            current.lines.append(
                DiffLine(
                    file_path=current.file_path,
                    content=content,
                    kind="context",
                    old_lineno=old_lineno,
                    new_lineno=new_lineno,
                )
            )
            old_lineno += 1
            new_lineno += 1

    return patches
