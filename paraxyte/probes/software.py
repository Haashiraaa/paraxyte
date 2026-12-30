"""Software: does the server run a program with known security holes?

Compares the versions that the server shows with osv.dev, which only gets the name and version of a program, and never
the address of the site. A version number is not proof: many Linux systems repair a hole without changing it."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from packaging.version import InvalidVersion, Version

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.probes.base import Probe
from paraxyte.schemas import Category, Finding, Note, Page, Server, Severity
from paraxyte.wording import listed, plural

PROGRAMS = Path(__file__).parent / "software.toml"
HOLES = "https://api.osv.dev/v1/query"
SHOWN = re.compile(r"([A-Za-z][\w.-]*)/(\d+(?:\.\d+)+)")       # nginx/1.18.0
# systems that repair holes without changing the version, when the server says it runs on one
SYSTEM = re.compile(r"ubuntu|debian|red hat|centos|rocky|almalinux|fedora|amazon|suse|raspbian|\bdeb\d", re.IGNORECASE)
WORDS = {"critical": Severity.HIGH, "high": Severity.HIGH, "low": Severity.LOW}     # never critical, because it is not proof
ORDER = list(Severity)


@dataclass(frozen=True)
class Program:
    name: str           # as the server shows it
    version: str
    repaired: bool      # its system may have repaired the holes already


@lru_cache
def load() -> dict[str, Any]:
    return tomllib.loads(PROGRAMS.read_text(encoding="utf-8"))


class Software(Probe):
    name = "software"
    checks = "server programs with known security holes"

    def look(self, server: Server, timeout: int) -> list[Finding | Note]:
        shown = list(programs(server.home))
        if not shown:
            return [Note(self.name, (
                "The server does not show the versions of its programs, which is good. It also means that nobody looked "
                "for known holes in them, so keep them up to date."
            ))]
        known = [program for program in shown if program.name.lower() in load()["programs"]]
        found = [self._check(program, server, timeout) for program in known]
        return [*(finding for finding in found if finding), *self._others(shown, known)]

    def _check(self, program: Program, server: Server, timeout: int) -> Finding | None:
        holes = known_holes(program, timeout)
        if not holes:
            return None
        severity = min((WORDS.get(word(hole), Severity.MEDIUM) for hole in holes), key=ORDER.index)
        return Finding(
            scanner=self.name,
            rule="old-software",
            topic=f"old-software:{program.name}",
            title=f"{program.name} {program.version} may have {plural(len(holes), 'known security hole')}",
            severity=Severity.MEDIUM if program.repaired and severity is Severity.HIGH else severity,
            category=Category.SECURITY,
            file=server.url,
            advice=advice(program, holes),
        )

    def _others(self, shown: Iterable[Program], known: Iterable[Program]) -> list[Note]:
        names = [f"{program.name} {program.version}" for program in shown if program not in known]
        return [Note(self.name, f"Not checked for known security holes: {listed(names)}.")] if names else []


def programs(page: Page) -> Iterator[Program]:
    """Each program once. PHP and others show themselves in a header of their own."""
    text = " ".join(page.header(name) for name in ("server", "x-powered-by"))
    for name, version in dict.fromkeys(SHOWN.findall(text)):
        yield Program(name, version, bool(SYSTEM.search(text)))


def known_holes(program: Program, timeout: int) -> list[dict[str, Any]]:
    """Each hole once: the same one is often on the list under several names."""
    question = {"package": _package(program), "version": program.version}
    try:
        answer = httpx.post(HOLES, json=question, timeout=timeout).raise_for_status().json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ScanFailed(f"the list of known holes at osv.dev could not be read: {exc}") from exc
    seen: set[str] = set(load()["wrong"])
    holes = []
    for hole in answer.get("vulns", []):
        names = {hole["id"], *hole.get("aliases", [])}
        if not names & seen:
            holes.append(hole)
        seen |= names
    return holes


def _package(program: Program) -> dict[str, str]:
    place = load()["programs"][program.name.lower()]
    return {"ecosystem": place["ecosystem"], "name": place["package"]}


def word(hole: dict[str, Any]) -> str:
    return str(hole.get("database_specific", {}).get("severity") or "").lower()


def advice(program: Program, holes: Iterable[dict[str, Any]]) -> str:
    fixes = [fix for hole in holes if (fix := first_fix(program.version, hole))]
    newest = f"Update {program.name} to {max(fixes)} or newer." if fixes else f"Look for a newer {program.name}."
    if program.repaired:
        return (
            "Install the updates of your system. It may have repaired these holes already without changing the version "
            f"number, and then this is no problem. Otherwise: {newest}"
        )
    return f"{newest} If it came with your Linux system, install the system's updates: it may keep the old number."


def first_fix(version: str, hole: dict[str, Any]) -> Version | None:
    """The smallest step up that repairs it, as one hole is often repaired in several release lines."""
    fixes = [
        fix
        for affected in hole.get("affected", [])
        for versions in affected.get("ranges", [])
        if versions["type"] != "GIT"
        for event in versions["events"]
        if "fixed" in event and (fix := read(event["fixed"])) and fix > Version(version)
    ]
    return min(fixes, default=None)


def read(text: str) -> Version | None:
    try:
        return Version(text)
    except InvalidVersion:
        return None
