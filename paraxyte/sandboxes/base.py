"""The sandbox kind: a place to run a project's own tests, away from the project itself."""
from __future__ import annotations

import subprocess
from abc import abstractmethod
from collections.abc import Sequence
from pathlib import Path
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import TestRun

NO_TESTS = 5            # what pytest answers when it finds none
LINES = 25


class Sandbox(Plugin):
    """A new sandbox only has to write `run_tests()`."""

    kind = "sandbox"
    registry: ClassVar = {}

    @abstractmethod
    def run_tests(self, root: Path, timeout: int) -> TestRun:
        """Keep the project's code away from the person's files, keys and internet as well as you can."""


def read_tests(done: subprocess.CompletedProcess[bytes], command: Sequence[str]) -> TestRun:
    if done.returncode == NO_TESTS and "pytest" in command:
        return TestRun(None, "the project has no tests")
    return TestRun(done.returncode == 0, last_lines(done))


def last_lines(done: subprocess.CompletedProcess[bytes]) -> str:
    text = (done.stdout + b"\n" + done.stderr).decode("utf-8", errors="replace").strip()
    return "\n".join(text.splitlines()[-LINES:])[-3000:]
