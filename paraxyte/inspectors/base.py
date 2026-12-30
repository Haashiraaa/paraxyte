"""The inspector kind: judges how well a server is locked down, from what it said about itself."""
from __future__ import annotations

from abc import abstractmethod
from collections.abc import Sequence
from typing import ClassVar

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.plugins import Plugin
from paraxyte.schemas import Category, Finding, Machine, Note, Severity


class Inspector(Plugin):
    """A new inspector only has to write `inspect()`, and to say what it `checks`.

    It never runs anything on the server. What it needs to know is asked in paraxyte/servers/look.sh, which only reads."""

    kind = "inspector"
    registry: ClassVar = {}
    checks: ClassVar[str]           # in plain words, for the report

    @abstractmethod
    def inspect(self, machine: Machine, timeout: int) -> Sequence[Finding | Note]:
        """Raises ScanFailed rather than returning a result that looks clean."""

    def finding(self, topic: str, title: str, severity: Severity, where: str, advice: str = "") -> Finding:
        """`where` says what to look at, such as "SSH settings"."""
        return Finding(self.name, topic, topic, title, severity, Category.SECURITY, where, advice=advice)

    def need_admin(self, machine: Machine) -> None:
        if not machine.admin:
            raise ScanFailed("it needs sudo on the server. Run the check in a terminal and give the password when asked.")
