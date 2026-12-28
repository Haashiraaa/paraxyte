"""Sentences that every reporter uses, so they all say the same thing."""
from __future__ import annotations

from paraxyte.schemas import Finding, Report, Severity


def verdict(report: Report) -> str:
    """The report in one sentence. It never says "ready" when a check did not run."""
    critical, high = report.count(Severity.CRITICAL), report.count(Severity.HIGH)
    if critical:
        return f"Not ready to go live. Fix {plural(critical, 'critical issue')} first."
    if high:
        return f"Not ready to go live. Fix {plural(high, 'serious issue')} first."
    if report.skipped:
        return f"No serious issues found, but {plural(len(report.skipped), 'check')} did not run."
    return "No serious issues found."


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def where(finding: Finding) -> str:
    return f"{finding.file}, line {finding.line}" if finding.line else finding.file
