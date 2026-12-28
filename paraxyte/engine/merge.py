"""Turns raw findings into an ordered list with no duplicates. No files, no network."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable

from paraxyte.schemas import Finding


def merge(findings: Iterable[Finding]) -> list[tuple[Finding, tuple[str, ...]]]:
    """One entry per problem, most serious first, with the names of the scanners that saw it."""
    groups: defaultdict[tuple[str, int, str], list[Finding]] = defaultdict(list)
    for finding in findings:
        groups[finding.file, finding.line, finding.topic].append(finding)
    merged = [(worst(group), names(group)) for group in groups.values()]
    return sorted(merged, key=lambda pair: order(pair[0]))


def worst(group: list[Finding]) -> Finding:
    return min(group, key=lambda finding: finding.severity.rank)


def names(group: list[Finding]) -> tuple[str, ...]:
    return tuple(sorted({finding.scanner for finding in group}))


def order(finding: Finding) -> tuple[int, str, int, str]:
    return finding.severity.rank, finding.file, finding.line, finding.topic


def secret_lines(findings: Iterable[Finding]) -> set[tuple[str, int]]:
    """Lines whose code must not be shown, whichever finding is being shown."""
    return {(finding.file, finding.line) for finding in findings if finding.secret}
