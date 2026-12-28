"""OSV-Scanner: packages with known security holes.

It sends the names and versions of the project's packages to osv.dev and deps.dev, never its code."""
from __future__ import annotations

import re
from typing import Any

from paraxyte.scanners.base import Scanner, find_program, relative, run_json
from paraxyte.schemas import Category, Finding, Project, Severity

# without exact versions nothing can be looked up, and that must not look like a clean result
REASONS = {128: "it found no list of packages with exact versions, such as requirements.txt or a lock file."}
LIMITS = ((9.0, Severity.CRITICAL), (7.0, Severity.HIGH), (4.0, Severity.MEDIUM))


class Osv(Scanner):
    name = "osv"
    checks = "packages with known security holes"
    install_hint = "https://github.com/google/osv-scanner/releases"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        program = find_program("osv-scanner", self.settings.program, self.install_hint)
        command = [program, "scan", "source", "-r", "--format", "json", str(project.root)]
        answer = run_json(command, project.root, timeout, ok=(0, 1), known=REASONS)
        return [
            self._finding(package, relative(source["source"]["path"], project.root))
            for source in answer.get("results") or []
            for package in source["packages"]
            if package.get("vulnerabilities")
        ]

    def _finding(self, row: dict[str, Any], file: str) -> Finding:
        package, holes = row["package"], len(row["groups"])
        known = "1 known security hole" if holes == 1 else f"{holes} known security holes"
        return Finding(
            scanner=self.name,
            rule=row["groups"][0]["ids"][0],
            topic=f"package:{package['name']}",
            title=f"{package['name']} {package['version']} has {known}",
            severity=worst(row["groups"]),
            category=Category.SECURITY,
            file=file,
            advice=upgrade_advice(package["name"], row["vulnerabilities"]),
        )


def worst(groups: list[dict[str, Any]]) -> Severity:
    """A hole nobody has scored yet counts as medium, so it is not overlooked."""
    score = max(float(group.get("max_severity") or 4.0) for group in groups)
    return next((severity for limit, severity in LIMITS if score >= limit), Severity.LOW)


def upgrade_advice(name: str, vulnerabilities: list[dict[str, Any]]) -> str:
    fixes = [first_fix(name, vulnerability) for vulnerability in vulnerabilities]
    known = [fix for fix in fixes if fix]
    if not known:
        return f"No fixed version of {name} is known yet. Look for a replacement."
    advice = f"Upgrade {name} to {max(known, key=version_key)} or newer."
    return advice if len(known) == len(fixes) else f"{advice} Some of its holes have no fix yet."


def first_fix(name: str, vulnerability: dict[str, Any]) -> str:
    """The newest version named as a fix, as one hole can be fixed in several release lines."""
    fixes = [
        event["fixed"]
        for affected in vulnerability.get("affected", [])
        if affected.get("package", {}).get("name") == name
        for versions in affected.get("ranges", [])
        if versions["type"] != "GIT"
        for event in versions["events"]
        if "fixed" in event
    ]
    return max(fixes, key=version_key, default="")


def version_key(version: str) -> list[int]:
    return [int(number) for number in re.findall(r"\d+", version)]
