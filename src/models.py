"""Shared data models for diff review results."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


RISK_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass(frozen=True)
class DiffLine:
    """One parsed line from a unified diff hunk."""

    file_path: str
    content: str
    kind: str
    old_lineno: int | None = None
    new_lineno: int | None = None


@dataclass
class FilePatch:
    """Parsed changes for one file in a unified diff."""

    old_path: str
    new_path: str
    lines: list[DiffLine] = field(default_factory=list)

    @property
    def file_path(self) -> str:
        return self.new_path if self.new_path != "/dev/null" else self.old_path

    def added_lines(self) -> list[DiffLine]:
        return [line for line in self.lines if line.kind == "added"]


@dataclass(frozen=True)
class Issue:
    """A single review finding."""

    rule_id: str
    category: str
    risk_level: str
    file_path: str
    line_number: int | None
    title: str
    explanation: str
    suggested_fix: str
    source: str = "rule"
    evidence: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewResult:
    """Structured output for a completed review pass."""

    mode: str
    issues: list[Issue]
    metadata: dict[str, Any] = field(default_factory=dict)

    def summary(self) -> dict[str, Any]:
        by_category: dict[str, int] = {}
        by_risk: dict[str, int] = {}
        max_risk = "low"

        for issue in self.issues:
            by_category[issue.category] = by_category.get(issue.category, 0) + 1
            by_risk[issue.risk_level] = by_risk.get(issue.risk_level, 0) + 1
            if RISK_ORDER.get(issue.risk_level, 0) > RISK_ORDER.get(max_risk, 0):
                max_risk = issue.risk_level

        return {
            "issue_count": len(self.issues),
            "max_risk": max_risk if self.issues else "none",
            "by_category": dict(sorted(by_category.items())),
            "by_risk": dict(sorted(by_risk.items())),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "summary": self.summary(),
            "issues": [issue.to_dict() for issue in self.issues],
            "metadata": self.metadata,
        }
