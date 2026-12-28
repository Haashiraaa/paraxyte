"""Tries a fix: checks the project before and after it, on two copies, and compares."""
from __future__ import annotations

import tempfile
from collections import Counter
from collections.abc import Container, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from paraxyte.engine.copy import apply, copy_project
from paraxyte.engine.merge import merge
from paraxyte.engine.run import scan_all
from paraxyte.exceptions.errors import SandboxFailed, SandboxMissing
from paraxyte.sandboxes.base import Sandbox
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Change, Finding, FixResult, Project, Skipped, TestRun


@dataclass(frozen=True)
class State:
    """What is known about one copy."""

    findings: list[Finding]
    skipped: list[Skipped]
    tests: TestRun


def try_fix(
    project: Project,
    changes: Sequence[Change],
    scanners: Sequence[Scanner],
    sandbox: Sandbox,
    timeout: int,
) -> FixResult:
    with tempfile.TemporaryDirectory(prefix="paraxyte-") as folder:
        before = copy_project(project.root, Path(folder) / "before")
        after = copy_project(project.root, Path(folder) / "after")
        apply(changes, after)
        with ThreadPoolExecutor(max_workers=2) as pool:
            states = pool.map(lambda root: examine(root, scanners, sandbox, timeout), (before, after))
            return compare(*states, files={change.file for change in changes})


def examine(root: Path, scanners: Sequence[Scanner], sandbox: Sandbox, timeout: int) -> State:
    results = scan_all(Project(root.name, root), scanners, timeout)
    return State(results.findings, results.skipped, run_tests(root, sandbox, timeout))


def run_tests(root: Path, sandbox: Sandbox, timeout: int) -> TestRun:
    try:
        return sandbox.run_tests(root, timeout)
    except (SandboxMissing, SandboxFailed) as exc:
        return TestRun(None, str(exc))


def compare(before: State, after: State, files: Container[str] = ()) -> FixResult:
    """A scanner that ran on only one of the copies would look like problems coming or going."""
    skipped = {skip.scanner: skip for skip in (*before.skipped, *after.skipped)}
    old, new = (known(state.findings, skipped) for state in (before, after))
    return FixResult(
        solved=missing_from(old, new),
        added=(added := missing_from(new, old)),
        left=[finding for finding in new if finding.file in files and finding not in added],
        tests_before=before.tests,
        tests_after=after.tests,
        skipped=list(skipped.values()),
    )


def known(findings: list[Finding], skipped: Container[str]) -> list[Finding]:
    return [finding for finding, _ in merge([f for f in findings if f.scanner not in skipped])]


def missing_from(here: list[Finding], there: list[Finding]) -> list[Finding]:
    """Compared by file and topic, and not by line, because a fix moves the lines below it."""
    left = Counter((finding.file, finding.topic) for finding in there)
    missing = []
    for finding in here:
        key = finding.file, finding.topic
        if left[key]:
            left[key] -= 1
        else:
            missing.append(finding)
    return missing
