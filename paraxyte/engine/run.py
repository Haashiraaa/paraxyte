"""The core: takes a project, runs the scanners on it and turns what they find into one report.

It never knows which source, scanner, explainer or reporter it is talking to."""
from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime

from paraxyte.engine.merge import merge, secret_lines
from paraxyte.engine.snippets import read_snippet
from paraxyte.exceptions.errors import ParaxyteError
from paraxyte.explainers.base import Explainer
from paraxyte.logger import report_error
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Finding, Issue, Project, Report, Skipped


def check(
    project: Project,
    scanners: Sequence[Scanner],
    explainer: Explainer,
    budget: Budget,
    timeout: int,
    now: datetime,
) -> Report:
    results = scan_all(project, scanners, timeout)
    return Report(
        project=project.name,
        checked_at=now,
        budget=budget,
        issues=to_issues(results.findings, project, explainer),
        skipped=results.skipped,
        ran=results.ran,
    )


@dataclass(frozen=True)
class Results:
    findings: list[Finding]
    skipped: list[Skipped]
    ran: list[str]


def scan_all(project: Project, scanners: Sequence[Scanner], timeout: int) -> Results:
    with ThreadPoolExecutor(max_workers=len(scanners) or 1) as pool:
        results = list(pool.map(lambda scanner: run_one(scanner, project, timeout), scanners))
    return Results(
        findings=[found for result in results if isinstance(result, list) for found in result],
        skipped=[result for result in results if isinstance(result, Skipped)],
        ran=[s.name for s, result in zip(scanners, results, strict=True) if isinstance(result, list)],
    )


def run_one(scanner: Scanner, project: Project, timeout: int) -> list[Finding] | Skipped:
    """One broken scanner must not stop the others, but the report has to say that it did not run."""
    try:
        return scanner.scan(project, timeout)
    except ParaxyteError as exc:
        reason = str(exc)
    except Exception as exc:
        report_error(f"{scanner.name} failed", exc, context=f"scanning with {scanner.name}")
        reason = "it failed unexpectedly. The details are in Paraxyte's error log."
    return Skipped(scanner.name, scanner.checks, reason)


def to_issues(findings: list[Finding], project: Project, explainer: Explainer) -> list[Issue]:
    hidden = secret_lines(findings)
    return [
        to_issue(finding, found_by, read_snippet(project.root, finding, hidden), explainer)
        for finding, found_by in merge(findings)
    ]


def to_issue(
    finding: Finding, found_by: tuple[str, ...], snippet: str, explainer: Explainer
) -> Issue:
    return Issue(finding, found_by, snippet, explainer.explain(finding, snippet))
