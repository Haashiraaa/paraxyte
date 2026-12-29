"""The core: takes a project or a server, runs the checks on it and turns what they find into one report.

It never knows which source, scanner, probe, explainer or reporter it is talking to."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from paraxyte.engine.merge import merge, secret_lines
from paraxyte.engine.snippets import read_shape, read_snippet
from paraxyte.exceptions.errors import ParaxyteError
from paraxyte.explainers.base import Explainer
from paraxyte.languages import count_languages
from paraxyte.logger import report_error
from paraxyte.probes.base import Probe
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import (
    Budget,
    CodeLine,
    Finding,
    Issue,
    Language,
    Note,
    Project,
    Report,
    Server,
    Skipped,
)

Checker = Scanner | Probe


def check(
    project: Project,
    scanners: Sequence[Scanner],
    explainer: Explainer,
    budget: Budget,
    timeout: int,
    now: datetime,
) -> Report:
    found = count_languages(project.root)
    useful = [scanner for scanner in scanners if not scanner.languages or found.keys() & set(scanner.languages)]
    results = scan_all(project, useful, timeout)
    known = {language for scanner in useful for language in scanner.languages}
    return Report(
        project=project.name,
        checked_at=now,
        budget=budget,
        issues=to_issues(results.findings, project, explainer),
        skipped=results.skipped,
        ran=results.ran,
        notes=results.notes,
        languages=[Language(name, files, name in known) for name, files in found.items()],
        shapes=to_shapes(results.findings, project),
    )


def check_server(
    server: Server,
    probes: Sequence[Probe],
    explainer: Explainer,
    budget: Budget,
    timeout: int,
    now: datetime,
) -> Report:
    results = run_all(probes, lambda probe: probe.look(server, timeout))
    return Report(
        project=server.url.split("://")[1],
        checked_at=now,
        budget=budget,
        issues=[to_issue(found, by, found.sample, explainer) for found, by in merge(results.findings)],
        skipped=results.skipped,
        ran=results.ran,
        live=True,
    )


@dataclass(frozen=True)
class Results:
    findings: list[Finding]
    notes: list[Note]
    skipped: list[Skipped]
    ran: list[str]


def scan_all(project: Project, scanners: Sequence[Scanner], timeout: int) -> Results:
    return run_all(scanners, lambda scanner: scanner.scan(project, timeout))


def run_all(checkers: Sequence[Checker], look: Callable[[Any], Sequence[Finding | Note]]) -> Results:
    with ThreadPoolExecutor(max_workers=len(checkers) or 1) as pool:
        results = list(pool.map(lambda checker: run_one(checker, look), checkers))
    said = [item for result in results if not isinstance(result, Skipped) for item in result]
    return Results(
        findings=[item for item in said if isinstance(item, Finding)],
        notes=[item for item in said if isinstance(item, Note)],
        skipped=[result for result in results if isinstance(result, Skipped)],
        ran=[c.name for c, result in zip(checkers, results, strict=True) if not isinstance(result, Skipped)],
    )


def run_one(
    checker: Checker, look: Callable[[Any], Sequence[Finding | Note]]
) -> Sequence[Finding | Note] | Skipped:
    """One broken scanner must not stop the others, but the report has to say that it did not run."""
    try:
        return look(checker)
    except ParaxyteError as exc:
        reason = str(exc)
    except Exception as exc:
        report_error(f"{checker.name} failed", exc, context=f"scanning with {checker.name}")
        reason = "it failed unexpectedly. The details are in Paraxyte's error log."
    return Skipped(checker.name, checker.checks, reason)


def to_issues(findings: list[Finding], project: Project, explainer: Explainer) -> list[Issue]:
    hidden = secret_lines(findings)
    return [
        to_issue(finding, found_by, read_snippet(project.root, finding, hidden), explainer)
        for finding, found_by in merge(findings)
    ]


def to_shapes(findings: list[Finding], project: Project) -> dict[str, list[CodeLine]]:
    hidden = secret_lines(findings)
    return {file: read_shape(project.root, file, hidden) for file in {f.file for f in findings}}


def to_issue(
    finding: Finding, found_by: tuple[str, ...], snippet: str, explainer: Explainer
) -> Issue:
    return Issue(finding, found_by, snippet, explainer.explain(finding, snippet))
