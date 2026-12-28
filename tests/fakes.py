"""Stand-ins for plug-ins, and quick ways to make the data they pass around."""
from __future__ import annotations

from dataclasses import replace

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Category, Finding, Project, Severity

FINDING = Finding(
    "fake", "F1", "sql-injection", "A hole", Severity.HIGH, Category.SECURITY, "app.py", 1
)


def finding(**changes) -> Finding:
    return replace(FINDING, **changes)


class Finds(Scanner):
    name = "test-finds"
    checks = "holes"
    found = (FINDING,)

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        return list(self.found)


class Fails(Scanner):
    name = "test-fails"
    checks = "packages"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        raise ScanFailed("no internet")


class Crashes(Scanner):
    name = "test-crashes"
    checks = "bugs"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        raise ZeroDivisionError
