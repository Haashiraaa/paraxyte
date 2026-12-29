"""What someone can do about a language that no scanner reads: update Paraxyte, or add a scanner of their own.

Paraxyte's page on PyPI says which languages the newest version reads, in keywords such as `checks-python`. Asking for
that page tells PyPI nothing about the project."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import version

import httpx
from packaging.version import Version

from paraxyte.scanners.base import Scanner
from paraxyte.wording import listed

PAGE = "https://pypi.org/pypi/paraxyte/json"
TIMEOUT = 5         # seconds. It is only advice, so nobody should wait long for it
MARK = "checks-"
UPDATE = "Update with: pipx upgrade paraxyte"


@dataclass(frozen=True)
class Newest:
    version: str
    reads: frozenset[str]       # in small letters


def ask() -> Newest | None:
    """None when it cannot be known, such as without internet."""
    try:
        facts = httpx.get(PAGE, timeout=TIMEOUT).raise_for_status().json()["info"]
        words = [word.strip().lower() for word in (facts["keywords"] or "").split(",")]
        newest = Newest(facts["version"], frozenset(word.removeprefix(MARK) for word in words if word.startswith(MARK)))
        return newest if Version(newest.version) > Version(version("paraxyte")) else Newest("", frozenset())
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return None


def advice(unread: Sequence[str]) -> list[str]:
    """One line for each thing that can be done about these languages."""
    known = {language for scanner in map(Scanner.get, Scanner.names()) for language in scanner.languages}
    left_out = [name for name in unread if name in known]
    unknown = [name for name in unread if name not in known]
    lines = [f"Your settings leave out the scanners that read {listed(left_out)}."] if left_out else []
    return [*lines, *(update_or_add(unknown, ask()) if unknown else [])]


def update_or_add(languages: Sequence[str], newest: Newest | None) -> list[str]:
    if not newest:
        return [
            f"A newer Paraxyte may be able to check {listed(languages)}. {UPDATE}",
            f"You can also add a scanner of your own. {start(languages[0])}",
        ]
    ready = [name for name in languages if name.lower() in newest.reads]
    others = [name for name in languages if name not in ready]
    lines = [f"Paraxyte {newest.version} can check {listed(ready)}. {UPDATE}"] if ready else []
    if others:
        lines.append(f"No version of Paraxyte checks {listed(others)} yet, but you can add a scanner of your own. {start(others[0])}")
    return lines


def start(language: str) -> str:
    return f"Start one with: paraxyte setup plugin {short_name(language)}"


def short_name(language: str) -> str:
    """Safe to type in a terminal and to use as the name of a file: C# becomes csharp."""
    return language.lower().replace("#", "sharp").replace("+", "p")
