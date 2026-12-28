"""The source kind: somewhere a project to check comes from."""
from __future__ import annotations

from abc import abstractmethod
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import Project


class Source(Plugin):
    """A new source only has to write `fetch()`."""

    kind = "source"
    registry: ClassVar = {}

    @abstractmethod
    def fetch(self, target: str) -> Project:
        """Makes the project available as a folder on this computer."""
