"""The source kind: somewhere a project to check comes from."""
from __future__ import annotations

from abc import abstractmethod
from contextlib import AbstractContextManager
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import Project, ProjectChoice


class Source(Plugin):
    """A new source only has to write `fetch()`."""

    kind = "source"
    registry: ClassVar = {}

    @abstractmethod
    def fetch(self, target: str) -> AbstractContextManager[Project]:
        """The project as a folder on this computer. Anything downloaded is deleted when the check is over."""

    def choices(self) -> list[ProjectChoice]:
        """Projects to pick from, the most recently changed first. Most sources have no such list."""
        return []
