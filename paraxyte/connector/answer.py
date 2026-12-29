"""A report as plain data for Claude, short enough to fit in a conversation."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from paraxyte.schemas import Budget, Finding, FixResult, Issue, Report, Skipped, TestRun
from paraxyte.wording import fix_verdict, verdict, where

MAX_ISSUES = 40


def to_answer(report: Report, saved: Path) -> dict[str, Any]:
    paid = report.budget is not Budget.FREE
    return {
        "project": report.project,
        "verdict": verdict(report),
        "budget": report.budget.value,
        "checks_that_ran": report.ran,
        "checks_that_did_not_run": [not_checked(skipped) for skipped in report.skipped],
        "languages_checked": [language.name for language in report.languages if language.checked],
        "languages_not_checked": [language.name for language in report.unread],
        "what_to_do_about_those_languages": report.advice,
        "good_to_know": [note.text for note in report.notes],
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


def fix_answer(result: FixResult) -> dict[str, Any]:
    return {
        "works": result.works,
        "verdict": fix_verdict(result),
        "problems_solved": [short(finding) for finding in result.solved],
        "new_problems": [short(finding) for finding in result.added],
        "still_there_in_changed_files": [short(finding) for finding in result.left],
        "tests_before": tests(result.tests_before),
        "tests_after": tests(result.tests_after),
        "checks_that_did_not_run": [not_checked(skipped) for skipped in result.skipped],
    }


def not_checked(skipped: Skipped) -> str:
    return f"{skipped.checks} ({skipped.scanner}): {skipped.reason}"


def short(finding: Finding) -> str:
    return f"{finding.severity.value}: {finding.title} ({where(finding)})"


def tests(run: TestRun) -> dict[str, str]:
    result = {True: "passed", False: "failed", None: "did not run"}[run.passed]
    return {"result": result, "output": run.detail}
