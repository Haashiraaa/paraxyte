"""The probe kind: something that looks at a running server from the outside. A probe never attacks."""
from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sequence
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import Category, Finding, Note, Server, Severity


class Probe(Plugin):
    """A new probe only has to write `look()`, and to say what it `checks`.

    It may send what a visitor's browser could send, and nothing that changes data or tries to break in.
    A probe that asks for more than the home page must first call `need_yes()` from paraxyte/servers."""

    kind = "probe"
    registry: ClassVar = {}
    checks: ClassVar[str]           # in plain words, for the report

    @abstractmethod
    def look(self, server: Server, timeout: int) -> Sequence[Finding | Note]:
        """Raises ScanFailed rather than returning a result that looks clean."""

    def finding(self, topic: str, title: str, severity: Severity, where: str) -> Finding:
        """`where` is the address the problem is at."""
        return Finding(self.name, topic, topic, title, severity, Category.SECURITY, where)
