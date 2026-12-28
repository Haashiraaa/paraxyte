"""OSV-Scanner: packages with known security holes.

It sends the names and versions of the project's packages to osv.dev and deps.dev, never its code."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.scanners.base import Scanner, relative, run_json
from paraxyte.scanners.listed import listed_packages
from paraxyte.schemas import Category, Finding, Project, Severity

# when nothing can be looked up, that must not look like a clean result
NO_LIST = "it found no list of packages it can read, such as requirements.txt, pyproject.toml or a lock file."
LIMITS = ((9.0, Severity.CRITICAL), (7.0, Severity.HIGH), (4.0, Severity.MEDIUM))
Row = tuple[str, dict[str, Any]]      # the file that names a package, and what is known about it


class Osv(Scanner):
    name = "osv"
    checks = "packages with known security holes"
    program = "osv-scanner"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        rows = self._look_up(["-r", str(project.root)], project.root, timeout)
        unclear = without_version(rows)
        listed = None if has_python(rows) else listed_packages(project.root)
        if listed:
            unclear["pyproject.toml"] = listed
        if not rows and listed is None:
            raise ScanFailed(NO_LIST)
        findings = [self._finding(row, file) for file, row in rows if row.get("vulnerabilities")]
        for file, names in unclear.items():
            findings += self._check_newest(file, names, timeout)
        return findings

    def _check_newest(self, file: str, names: list[str], timeout: int) -> list[Finding]:
        try:
            rows = self._newest(file, names, timeout)
            unknown = without_version(rows).get(file, [])
        except ScanFailed:
            rows, unknown = [], names
        findings = [self._finding(row, file) for _, row in rows if row.get("vulnerabilities")]
        return [*findings, self._unknown(file, unknown)] if unknown else findings

    def _unknown(self, file: str, names: list[str]) -> Finding:
        """Said as a problem of its own, because leaving these packages out would look like a clean result."""
        return Finding(
            scanner=self.name,
            rule="no-exact-version",
            topic="unchecked-package",
            title=f"Not checked for known security holes: {', '.join(sorted(set(names)))}",
            severity=Severity.MEDIUM,
            category=Category.SECURITY,
            file=file,
        )

    def _newest(self, file: str, names: list[str], timeout: int) -> list[Row]:
        """Looks up the newest versions that fit, which is what installing the project now would get."""
        with TemporaryDirectory(prefix="paraxyte-") as folder:
            path = Path(folder) / "requirements.txt"
            path.write_text("\n".join(map(any_version, names)), encoding="utf-8")
            return [(file, row) for _, row in self._look_up(["-L", str(path)], Path(folder), timeout)]

    def _look_up(self, where: list[str], root: Path, timeout: int) -> list[Row]:
        options = ["--all-packages", "--allow-no-lockfiles", "--format", "json"]
        command = [self.find_program(), "scan", "source", *options, *where]
        answer = run_json(command, root, timeout, ok=(0, 1))
        return [
            (relative(source["source"]["path"], root), row)
            for source in answer.get("results") or []
            for row in source["packages"]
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


def has_python(rows: list[Row]) -> bool:
    return any(row["package"].get("ecosystem") == "PyPI" for _, row in rows)


def without_version(rows: list[Row]) -> dict[str, list[str]]:
    """The names of Python packages whose version is not known, for each file."""
    names: defaultdict[str, list[str]] = defaultdict(list)
    for file, row in rows:
        package = row["package"]
        if package.get("ecosystem") == "PyPI" and not package.get("version"):
            names[file].append(package["name"])
    return names


def any_version(line: str) -> str:
    """A name alone is not looked up, but a name with a lower limit is."""
    return f"{line.strip()}>=0" if re.fullmatch(r"[\w.-]+(\[.*\])?", line.strip()) else line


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
