"""The sandbox kind: a sealed place to run a project's own tests."""
from __future__ import annotations

from abc import abstractmethod
from pathlib import Path
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import TestRun


class Sandbox(Plugin):
    """A new sandbox only has to write `run_tests()`."""

    kind = "sandbox"
    registry: ClassVar = {}

    @abstractmethod
    def run_tests(self, root: Path, timeout: int) -> TestRun:
        """The project's code is not trusted: it gets no internet, no secrets and no files but its own."""
