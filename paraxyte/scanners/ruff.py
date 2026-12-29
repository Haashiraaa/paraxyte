"""Ruff: bugs and slow patterns in Python code."""
from __future__ import annotations

import sys
from typing import Any

from paraxyte.scanners.base import Scanner, relative, run_json
from paraxyte.schemas import Category, Finding, Project, Severity

RULES = "F,B,E722,PLE,PERF,S110,S112,ASYNC"
NOT_HELPFUL = "B008,B904,B905,PERF203"      # B008 is how FastAPI is meant to be written

TOPICS = {
    "E722": "swallowed-error", "S110": "swallowed-error", "S112": "swallowed-error",
    "F401": "unused-code", "F841": "unused-code", "F811": "unused-code",
    "F821": "undefined-name", "B006": "mutable-default", "invalid-syntax": "syntax-error",
}
SEVERITIES = {
    "undefined-name": Severity.HIGH, "syntax-error": Severity.HIGH,
    "unused-code": Severity.LOW,
}


class Ruff(Scanner):
    name = "ruff"
    checks = "bugs and slow code"
    languages = ("Python",)

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        # -P: the project's own files must never be imported in place of ruff's
        command = [
            sys.executable, "-P", "-m", "ruff", "check", "--isolated", "--no-cache", "--exit-zero",
            "--select", RULES, "--ignore", NOT_HELPFUL, "--output-format", "json", ".",
        ]
        rows = run_json(command, project.root, timeout)
        return [self._finding(row, project) for row in rows]

    def _finding(self, row: dict[str, Any], project: Project) -> Finding:
        rule = row["code"] or "invalid-syntax"
        slow = rule.startswith(("PERF", "ASYNC"))
        topic = TOPICS.get(rule, "slow-pattern" if slow else "likely-bug")
        return Finding(
            scanner=self.name,
            rule=rule,
            topic=topic,
            title=row["message"].replace("`", "'"),
            severity=SEVERITIES.get(topic, Severity.LOW if slow else Severity.MEDIUM),
            category=Category.SLOW if slow else Category.BUGS,
            file=relative(row["filename"], project.root),
            line=row["location"]["row"],
        )
