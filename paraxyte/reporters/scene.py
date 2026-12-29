"""What the 3D picture in the browser report is drawn from: the shape of each file, and where its issues are.

Of a project's text only file names are in it. `templates/scene.js` draws them as a picture, never as part of the page."""
from __future__ import annotations

import re
from math import ceil
from typing import Any

from paraxyte.schemas import CodeLine, Finding, Report

ROWS = 85                       # a longer file is squeezed into this many lines


def scene(report: Report) -> dict[str, Any]:
    names = list(dict.fromkeys(issue.finding.file for issue in report.issues))
    findings = [issue.finding for issue in report.issues]
    return {
        "files": [{"name": short(name), "rows": rows(report.shapes.get(name, []))} for name in names],
        "issues": [
            {"file": names.index(found.file), "row": row_of(found, report), "severity": found.severity.value}
            for found in findings
        ],
    }


def short(name: str) -> str:
    """On a site every page has the same start, so only the rest of the address says which one it is."""
    return re.sub(r"^https?://([^/]+(?=/.))?", "", name)


def rows(shape: list[CodeLine]) -> list[tuple[int, int]]:
    """The indent and length of each line that is drawn. Of lines squeezed into one, the longest."""
    step = lines_per_row(shape)
    groups = [shape[at:at + step] for at in range(0, len(shape), step)]
    longest = [max(group, key=lambda line: line.length) for group in groups]
    return [(line.indent, line.length) for line in longest]


def row_of(finding: Finding, report: Report) -> int:
    """-1 when the issue is about the file as a whole."""
    shape = report.shapes.get(finding.file, [])
    return (finding.line - 1) // lines_per_row(shape) if 0 < finding.line <= len(shape) else -1


def lines_per_row(shape: list[CodeLine]) -> int:
    return ceil(len(shape) / ROWS) or 1
