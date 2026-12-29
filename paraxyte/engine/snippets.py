"""Reads the line of code a finding is about, and the shape of the file around it."""
from __future__ import annotations

from pathlib import Path

from paraxyte.schemas import CodeLine, Finding

MAX_LENGTH = 200
HIDDEN = CodeLine(0, 40)        # the length of a secret is a secret too


def read_snippet(root: Path, finding: Finding, hidden: set[tuple[str, int]]) -> str:
    """Empty when there is no line, when it holds a secret, or when the file is outside the project."""
    if not finding.line or (finding.file, finding.line) in hidden:
        return ""
    lines = read_lines(root, finding.file)
    return lines[finding.line - 1].strip()[:MAX_LENGTH] if finding.line <= len(lines) else ""


def read_shape(root: Path, file: str, hidden: set[tuple[str, int]]) -> list[CodeLine]:
    """How the file looks from far away. Empty when it cannot be read."""
    return [
        HIDDEN if (file, number) in hidden else shape_of(line)
        for number, line in enumerate(read_lines(root, file), 1)
    ]


def shape_of(line: str) -> CodeLine:
    text = line.expandtabs(4).rstrip()
    code = text.lstrip()
    return CodeLine(len(text) - len(code), len(code))


def read_lines(root: Path, file: str) -> list[str]:
    path = (root / file).resolve()
    if not path.is_relative_to(root):
        return []
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
