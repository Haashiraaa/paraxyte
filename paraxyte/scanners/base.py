"""The scanner kind: something that finds problems in a project."""
from __future__ import annotations

import json
import subprocess
from abc import abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any, ClassVar

from pydantic import BaseModel, Field

from paraxyte.exceptions.errors import ScanFailed, ScannerMissing
from paraxyte.plugins import Plugin
from paraxyte.programs.locate import locate
from paraxyte.schemas import Finding, Project

RULES = Path(__file__).parent.parent / "rules"
SKIPPED_FOLDERS = (
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", ".tox", ".nox",
    "build", "dist", "site-packages",
)
NO_REASONS: Mapping[int, str] = {}


class ScannerSettings(BaseModel):
    program: str = Field(default="", description="path of the program, to use another one")


class Scanner(Plugin):
    """A new scanner only has to write `scan()`, and to say what it `checks`."""

    kind = "scanner"
    registry: ClassVar = {}
    checks: ClassVar[str]           # in plain words, for the report
    program: ClassVar[str] = ""     # the separate program it runs, if it needs one
    settings_model = ScannerSettings
    settings: ScannerSettings

    @abstractmethod
    def scan(self, project: Project, timeout: int) -> list[Finding]:
        """Raises ScannerMissing or ScanFailed rather than returning a result that looks clean."""

    def find_program(self) -> str:
        path = locate(self.program, self.settings.program)
        if not path:
            raise ScannerMissing(f"{self.program} is not installed. Run `paraxyte setup tools` to get it.")
        return path


def run_json(
    command: Sequence[str],
    cwd: Path,
    timeout: int,
    ok: Sequence[int] = (0,),
    known: Mapping[int, str] = NO_REASONS,
) -> Any:  # noqa: ANN401
    """Runs a scanner and reads its JSON. An unexpected exit code is a failure, never a clean result.

    `known` gives the reason in plain words for exit codes whose meaning is known."""
    try:
        done = subprocess.run(
            command,
            cwd=cwd,
            timeout=timeout,
            capture_output=True,
            stdin=subprocess.DEVNULL,     # the connector talks to Claude over it
            encoding="utf-8",
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise ScanFailed(f"it took longer than {timeout} seconds") from None
    if done.returncode not in ok:
        unknown = f"it stopped with code {done.returncode}: {last_line(done.stderr)}"
        raise ScanFailed(known.get(done.returncode, unknown))
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError:
        raise ScanFailed(f"its answer could not be read: {last_line(done.stderr)}") from None


def last_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[-1][:300] if lines else "no message"


def relative(path: str, root: Path) -> str:
    """The path inside the project, with forward slashes on every system."""
    full = root / path
    return full.relative_to(root).as_posix() if full.is_relative_to(root) else Path(path).name


def in_skipped_folder(file: str) -> bool:
    return any(folder in SKIPPED_FOLDERS for folder in PurePosixPath(file).parts[:-1])
