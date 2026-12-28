"""The reporter kind: shows a finished report."""
from __future__ import annotations

from abc import abstractmethod
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import Report


class Reporter(Plugin):
    """A new reporter only has to write `show()`."""

    kind = "reporter"
    registry: ClassVar = {}

    @abstractmethod
    def show(self, report: Report) -> None:
        """Shows or saves the report."""
