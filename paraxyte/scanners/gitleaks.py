"""Gitleaks: passwords and keys left in files."""
from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

from paraxyte.scanners.base import (
    RULES,
    Scanner,
    find_program,
    in_skipped_folder,
    relative,
    run_json,
)
from paraxyte.schemas import Category, Finding, Project, Severity


class Gitleaks(Scanner):
    name = "gitleaks"
    checks = "passwords and keys left in files"
    install_hint = "https://github.com/gitleaks/gitleaks/releases"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        program = find_program(self.name, self.settings.program, self.install_hint)
        # --redact: the secret itself never reaches Paraxyte
        command = [
            program, "dir", str(project.root), "--report-format", "json", "--report-path", "-",
            "--redact", "--no-banner", "--exit-code", "0", "--log-level", "error",
            "--config", str(RULES / "gitleaks.toml"),
        ]
        rows = run_json(command, project.root, timeout)
        found = [(row, relative(row["File"], project.root)) for row in rows]
        return [
            self._finding(row, file, project.from_git)
            for row, file in found
            if not in_skipped_folder(file)
        ]

    def _finding(self, row: dict[str, Any], file: str, in_git: bool) -> Finding:
        if PurePosixPath(file).name.startswith(".env") and not in_git:
            return self._env_file(file)
        return Finding(
            scanner=self.name,
            rule=row["RuleID"],
            topic="secret-in-code",
            title=f"A secret is written in this file ({row['RuleID'].replace('-', ' ')})",
            severity=Severity.CRITICAL,
            category=Category.SECURITY,
            file=file,
            line=row["StartLine"],
            secret=True,
        )

    def _env_file(self, file: str) -> Finding:
        """The right place for secrets, as long as it stays out of Git. One finding for the whole file."""
        return Finding(
            scanner=self.name,
            rule="env-file",
            topic="env-file",
            title="This file holds secrets, so make sure it is not in Git",
            severity=Severity.MEDIUM,
            category=Category.SECURITY,
            file=file,
            secret=True,
        )
