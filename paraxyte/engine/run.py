"""The core: takes a project or a server, runs the checks on it and turns what they find into one report.

It never knows which source, scanner, probe, explainer or reporter it is talking to."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any

from paraxyte.engine.merge import merge, secret_lines
from paraxyte.engine.snippets import read_shape, read_snippet
from paraxyte.exceptions.errors import ParaxyteError
from paraxyte.explainers.base import Explainer
from paraxyte.inspectors.base import Inspector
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
    Machine,
    Note,
    Project,
    Report,
    Server,
    Skipped,
)

Checker = Scanner | Probe | Inspector
TEST_FOLDERS = ("tests", "test")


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
    counted, left_out = without_tests(results.findings)
    known = {language for scanner in useful for language in scanner.languages}
    return Report(
        project=project.name,
        checked_at=now,
        budget=budget,
        issues=to_issues(counted, project, explainer),
        skipped=results.skipped,
        ran=results.ran,
        notes=[*results.notes, *left_out],
        languages=[Language(name, files, name in known) for name, files in found.items()],
        shapes=to_shapes(counted, project),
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
    return live_report(server.url.split("://")[1], results, explainer, budget, now)


def check_machine(
    machine: Machine,
    inspectors: Sequence[Inspector],
    explainer: Explainer,
    budget: Budget,
    timeout: int,
    now: datetime,
) -> Report:
    results = run_all(inspectors, lambda inspector: inspector.inspect(machine, timeout))
    return replace(live_report(machine.name, results, explainer, budget, now), inside=True)


def live_report(name: str, results: Results, explainer: Explainer, budget: Budget, now: datetime) -> Report:
    return Report(
        project=name,
        checked_at=now,
        budget=budget,
        issues=[to_issue(found, by, found.sample, explainer) for found, by in merge(results.findings)],
        skipped=results.skipped,
        ran=results.ran,
        notes=results.notes,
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


def without_tests(findings: list[Finding]) -> tuple[list[Finding], list[Note]]:
    """Tests do not run on a server, so only a secret in them counts. The report says how many were left out."""
    counted = [finding for finding in findings if finding.secret or not in_tests(finding.file)]
    if not (left := len(merge(findings)) - len(merge(counted))):
        return counted, []
    problems = "1 problem in a test folder was" if left == 1 else f"{left} problems in test folders were"
    return counted, [Note("tests", f"{problems} left out, because tests do not run on your server.")]


def in_tests(file: str) -> bool:
    return any(folder in TEST_FOLDERS for folder in PurePosixPath(file).parts[:-1])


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
