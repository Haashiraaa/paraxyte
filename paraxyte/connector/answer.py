"""A report as plain data for Claude, short enough to fit in a conversation."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from paraxyte.schemas import Budget, Issue, Report
from paraxyte.wording import verdict, where

MAX_ISSUES = 40


def to_answer(report: Report, saved: Path) -> dict[str, Any]:
    paid = report.budget is not Budget.FREE
    return {
        "project": report.project,
        "verdict": verdict(report),
        "budget": report.budget.value,
        "checks_that_ran": report.ran,
        "checks_that_did_not_run": [f"{s.checks} ({s.scanner}): {s.reason}" for s in report.skipped],
        "issues": [to_row(issue, paid) for issue in report.issues[:MAX_ISSUES]],
        "less_serious_issues_left_out": max(0, len(report.issues) - MAX_ISSUES),
        "full_report": str(saved),
    }


def to_row(issue: Issue, paid: bool) -> dict[str, Any]:
    """Empty values are left out. Code that holds a secret was already removed by the core."""
    finding, text = issue.finding, issue.explanation
    row = {
        "severity": finding.severity.value,
        "kind": finding.category.value,
        "title": finding.title,
        "where": where(finding),
        "code": issue.snippet,
        "problem": text.problem,
        "risk": text.risk,
        "fix": text.fix,
        "example": text.example,
        "paid_option": text.paid_option if paid else "",
        "found_by": ", ".join(issue.found_by),
    }
    return {name: value for name, value in row.items() if value}
