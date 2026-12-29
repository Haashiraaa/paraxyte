"""Opengrep: Paraxyte's own rules, in `paraxyte/rules/`, for Flask, Django and FastAPI projects."""
from __future__ import annotations

from typing import Any

from paraxyte.scanners.base import RULES, Scanner, relative, run_json
from paraxyte.schemas import SKIPPED_FOLDERS, Category, Finding, Project, Severity


class Opengrep(Scanner):
    name = "opengrep"
    checks = "holes and slow queries in web frameworks"
    languages = ("Python",)
    program = "opengrep"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        skipped = [f"--exclude={folder}" for folder in SKIPPED_FOLDERS]
        command = [
            self.find_program(), "scan", "--config", str(RULES), "--json", "--quiet",
            # a .semgrepignore in the project could hide files from us, so look for a name nobody uses
            "--no-git-ignore", "--semgrepignore-filename=.paraxyte-does-not-read-one", *skipped, ".",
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
