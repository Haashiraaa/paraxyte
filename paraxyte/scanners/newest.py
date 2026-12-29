"""Works out which version of a package installing the project now would bring, for lists that only give a range.

OSV-Scanner cannot do this for a range with two limits, such as `mcp>=2.4,<3`. It asks deps.dev, which OSV-Scanner
does too, so nobody new gets to see the names."""
from __future__ import annotations

from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import httpx
from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

VERSIONS = "https://api.deps.dev/v3/systems/pypi/packages/{}"
TIMEOUT = 15        # seconds for each package


def pin_all(lines: Iterable[str]) -> dict[str, str]:
    """Every line, and what it stands for."""
    lines = list(dict.fromkeys(lines))
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip(lines, pool.map(pin, lines), strict=True))


def pin(line: str) -> str:
    """`mcp>=2.4,<3` becomes `mcp==2.4.1`. A line stays as it is when no version can be worked out."""
    wanted = parse(line)
    if not wanted or wanted.url:
        return line.strip()
    extras = f"[{','.join(sorted(wanted.extras))}]" if wanted.extras else ""
    version = exact(wanted) or newest(wanted)
    return f"{wanted.name}{extras}{f'=={version}' if version else wanted.specifier}"


def parse(line: str) -> Requirement | None:
    try:
        return Requirement(line.split(" #")[0].strip())
    except InvalidRequirement:
        return None


def exact(wanted: Requirement) -> str:
    return next((s.version for s in wanted.specifier if s.operator == "==" and "*" not in s.version), "")


def newest(wanted: Requirement) -> str:
    """Leaves out versions made for testing, unless there is nothing else, just as pip does."""
    fitting = list(wanted.specifier.filter(versions_of(wanted.name)))
    return str(max(fitting)) if fitting else ""


def versions_of(name: str) -> list[Version]:
    """Empty when they cannot be known, such as without internet or for a private package."""
    try:
        answer = httpx.get(VERSIONS.format(quote(canonicalize_name(name), safe="")), timeout=TIMEOUT)
        rows = answer.raise_for_status().json()["versions"]
    except (httpx.HTTPError, ValueError, KeyError):
        return []
    return [version for row in rows if not row.get("isDeprecated") and (version := read(row["versionKey"]["version"]))]


def read(text: str) -> Version | None:
    try:
        return Version(text)
    except InvalidVersion:
        return None


def as_written(path: Path) -> dict[str, str]:
    """The line of each package, with its limits. Empty when a file is not a simple list."""
    try:
        text = path.read_text(encoding="utf-8") if path.suffix == ".txt" else ""
    except (OSError, UnicodeDecodeError):
        text = ""
    return {canonicalize_name(found.name): line for line in text.splitlines() if (found := parse(line))}


def is_range(line: str) -> bool:
    found = parse(line)
    return bool(found and not found.url and not exact(found))


def in_turns(lines: Iterable[str]) -> list[list[str]]:
    """Two versions of one package cannot be installed together, so the second goes in a list of its own."""
    turns: list[dict[str, str]] = []
    for line in dict.fromkeys(lines):
        found = parse(line)
        name = canonicalize_name(found.name) if found else line
        free = next((turn for turn in turns if name not in turn), None)
        if free is None:
            turns.append(free := {})
        free[name] = line
    return [list(turn.values()) for turn in turns]
