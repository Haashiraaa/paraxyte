"""Reads the line of code a finding is about."""
from __future__ import annotations

from pathlib import Path

from paraxyte.schemas import Finding

MAX_LENGTH = 200


def read_snippet(root: Path, finding: Finding, hidden: set[tuple[str, int]]) -> str:
    """Empty when there is no line, when it holds a secret, or when the file is outside the project."""
    path = (root / finding.file).resolve()
    if not finding.line or (finding.file, finding.line) in hidden or not path.is_relative_to(root):
        return ""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[finding.line - 1].strip()[:MAX_LENGTH] if finding.line <= len(lines) else ""
