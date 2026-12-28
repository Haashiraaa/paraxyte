"""Opengrep: Paraxyte's own rules, in `paraxyte/rules/`, for Flask, Django and FastAPI projects."""
from __future__ import annotations

from typing import Any

from paraxyte.scanners.base import RULES, SKIPPED_FOLDERS, Scanner, find_program, relative, run_json
from paraxyte.schemas import Category, Finding, Project, Severity


class Opengrep(Scanner):
    name = "opengrep"
    checks = "holes and slow queries in web frameworks"
    install_hint = "https://github.com/opengrep/opengrep/releases"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        program = find_program(self.name, self.settings.program, self.install_hint)
        skipped = [f"--exclude={folder}" for folder in SKIPPED_FOLDERS]
        command = [
            program, "scan", "--config", str(RULES), "--json", "--quiet", "--metrics=off",
            "--disable-version-check", "--no-git-ignore", *skipped, ".",
        ]
        rows = run_json(command, project.root, timeout)["results"]
        return [self._finding(row, project) for row in rows]

    def _finding(self, row: dict[str, Any], project: Project) -> Finding:
        about = row["extra"]["metadata"]
        return Finding(
            scanner=self.name,
            rule=row["check_id"].rsplit(".", 1)[-1],
            topic=about["topic"],
            title=row["extra"]["message"].strip(),
            severity=Severity(about["severity"]),
            category=Category(about["category"]),
            file=relative(row["path"], project.root),
            line=row["start"]["line"],
            secret=about.get("secret", False),
        )
