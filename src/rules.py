"""Rule-based static analysis for added lines in pull-request diffs."""

from __future__ import annotations

import re
from collections.abc import Iterable

from .diff_parser import parse_unified_diff
from .models import DiffLine, FilePatch, Issue, ReviewResult


SECRET_ASSIGNMENT_RE = re.compile(
    r"(?i)(?:^|[^A-Za-z0-9])(api[_-]?key|secret|token|password|passwd|private[_-]?key)"
    r"\s*[:=]\s*['\"]([^'\"]{8,})['\"]"
)
SQL_STRING_BUILD_RE = re.compile(
    r"(?i)\b\w+\s*=\s*f?['\"][^'\"]*\b(SELECT|INSERT|UPDATE|DELETE)\b[^'\"]*(\{|\+|%s)"
)
SQL_INJECTION_RE = re.compile(
    r"(?i)\b(execute|executemany|raw)\s*\(\s*(f['\"]|['\"][^'\"]*(%s|\{|\+)|.*\+.*)"
)
SUBPROCESS_SHELL_RE = re.compile(r"(?i)\bsubprocess\.(run|call|check_call|check_output|Popen)\s*\(.*shell\s*=\s*True")
OS_COMMAND_RE = re.compile(r"(?i)\bos\.(system|popen|spawn\w*)\s*\(")
DANGEROUS_FILE_RE = re.compile(
    r"(?i)\b(os\.remove|os\.unlink|shutil\.rmtree|Path\([^)]*\)\.unlink|Path\([^)]*\)\.rmdir)\s*\("
)
INPUT_RE = re.compile(
    r"(?i)\b(request\.(args|form|json|data|files)|request\.get_json\s*\(|input\s*\(|sys\.argv\b)"
)
TODO_RE = re.compile(r"(?i)#.*\b(TODO|FIXME|HACK|XXX)\b")


def _is_placeholder_secret(value: str) -> bool:
    lowered = value.lower()
    placeholders = ["example", "placeholder", "dummy", "changeme", "replace_me", "test-only"]
    return any(marker in lowered for marker in placeholders)


def _issue(
    line: DiffLine,
    rule_id: str,
    category: str,
    risk_level: str,
    title: str,
    explanation: str,
    suggested_fix: str,
) -> Issue:
    return Issue(
        rule_id=rule_id,
        category=category,
        risk_level=risk_level,
        file_path=line.file_path,
        line_number=line.new_lineno,
        title=title,
        explanation=explanation,
        suggested_fix=suggested_fix,
        evidence=line.content.strip(),
    )


def detect_rule_issues(patches: Iterable[FilePatch]) -> list[Issue]:
    """Run local static-analysis rules against added lines."""

    issues: list[Issue] = []
    added_lines: list[DiffLine] = []
    for patch in patches:
        added_lines.extend(patch.added_lines())

    for index, line in enumerate(added_lines):
        stripped = line.content.strip()
        if not stripped:
            continue

        secret_match = SECRET_ASSIGNMENT_RE.search(stripped)
        if secret_match and not _is_placeholder_secret(secret_match.group(2)):
            issues.append(
                _issue(
                    line,
                    "SEC001",
                    "hardcoded_secret",
                    "critical",
                    "Hardcoded secret-like value",
                    "The added line assigns a secret-like name to a literal value. Secrets committed to source control can be copied, logged, or reused outside the intended environment.",
                    "Read this value from an environment variable or a secret manager and rotate the exposed credential if it was real.",
                )
            )

        if stripped == "except:" or re.match(r"except\s+(Exception|BaseException)\s*:", stripped):
            next_line = ""
            if index + 1 < len(added_lines) and added_lines[index + 1].file_path == line.file_path:
                next_line = added_lines[index + 1].content.strip()
            risk = "high" if next_line in {"pass", "return None"} else "medium"
            issues.append(
                _issue(
                    line,
                    "ERR001",
                    "unsafe_exception_handling",
                    risk,
                    "Overly broad exception handler",
                    "The handler catches every exception class, which can hide programming errors and security failures.",
                    "Catch the specific exception type, log actionable context, and preserve the original error where callers need it.",
                )
            )

        if TODO_RE.search(stripped):
            risk = "medium" if re.search(r"(?i)(security|auth|validate|sanitize|temporary|bypass|bug)", stripped) else "low"
            issues.append(
                _issue(
                    line,
                    "MAINT001",
                    "suspicious_todo",
                    risk,
                    "Suspicious TODO or FIXME in changed code",
                    "The diff adds a TODO-style comment. In review-critical code, these often mark unfinished behavior or deferred risk.",
                    "Resolve the TODO before merge or link it to a tracked issue with a clear owner and acceptance criteria.",
                )
            )

        if SQL_STRING_BUILD_RE.search(stripped) or SQL_INJECTION_RE.search(stripped):
            issues.append(
                _issue(
                    line,
                    "SEC002",
                    "possible_sql_injection",
                    "critical",
                    "Possible SQL injection",
                    "The query appears to combine SQL text with runtime values. String-built SQL can allow user-controlled input to change query structure.",
                    "Use parameterized queries or the ORM query builder instead of formatting values into SQL strings.",
                )
            )

        if DANGEROUS_FILE_RE.search(stripped):
            issues.append(
                _issue(
                    line,
                    "FS001",
                    "dangerous_file_operation",
                    "high",
                    "Dangerous file operation",
                    "The code deletes files or directories from a path that may not be constrained by this change.",
                    "Validate and normalize the path, restrict it to an expected base directory, and avoid recursive deletion for user-controlled paths.",
                )
            )

        if SUBPROCESS_SHELL_RE.search(stripped) or OS_COMMAND_RE.search(stripped):
            issues.append(
                _issue(
                    line,
                    "SEC003",
                    "insecure_subprocess_usage",
                    "critical",
                    "Insecure subprocess usage",
                    "The command execution pattern can invoke a shell or compose command text, increasing command-injection risk.",
                    "Pass an argument list with shell disabled and validate any user-controlled arguments against an allowlist.",
                )
            )

        if INPUT_RE.search(stripped):
            nearby_lines: list[str] = []
            for item in added_lines[index : index + 4]:
                if item.file_path != line.file_path:
                    break
                nearby_lines.append(item.content.lower())
            nearby = "\n".join(nearby_lines)
            if not any(word in nearby for word in ["validate", "schema", "allowlist", "whitelist", "sanitize", "isinstance"]):
                issues.append(
                    _issue(
                        line,
                        "VAL001",
                        "missing_input_validation",
                        "medium",
                        "Input read without nearby validation",
                        "The change reads request, CLI, or interactive input without an obvious nearby validation step.",
                        "Validate type, shape, length, and allowed values before using the input in business logic or side effects.",
                    )
                )

    return issues


def review_diff_text(diff_text: str) -> ReviewResult:
    """Parse and review a diff using only local rules."""

    patches = parse_unified_diff(diff_text)
    issues = detect_rule_issues(patches)
    return ReviewResult(
        mode="rule-based",
        issues=issues,
        metadata={"files_reviewed": len(patches)},
    )
