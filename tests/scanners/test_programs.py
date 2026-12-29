"""The scanners that are separate programs, with recorded answers in place of the programs."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from paraxyte.exceptions.errors import ScannerMissing
from paraxyte.scanners import gitleaks, opengrep, osv
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Finding, Project, Severity

PROJECT = Project("shop", Path("/shop"))


def answer(monkeypatch: pytest.MonkeyPatch, module: Any, rows: Any) -> None:
    monkeypatch.setattr(Scanner, "find_program", lambda _: "program")
    monkeypatch.setattr(module, "run_json", lambda *_, **__: rows)


def leak(file: str) -> dict[str, Any]:
    return {"RuleID": "aws-access-token", "File": f"/shop/{file}", "StartLine": 3}


def fixed_in(*versions: str) -> dict[str, Any]:
    ranges = [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": v}]} for v in versions]
    return {"affected": [{"package": {"name": "flask"}, "ranges": ranges}]}


def osv_answer(score: str, *vulnerabilities: dict[str, Any]) -> dict[str, Any]:
    package = {
        "package": {"name": "flask", "version": "0.12"},
        "vulnerabilities": list(vulnerabilities),
        "groups": [{"ids": ["GHSA-1"], "max_severity": score}],
    }
    return {"results": [{"source": {"path": "/shop/requirements.txt"}, "packages": [package]}]}


def first_problem() -> Finding:
    return next(found for found in osv.Osv().scan(PROJECT, 9) if isinstance(found, Finding))


def test_gitleaks(monkeypatch: pytest.MonkeyPatch):
    answer(monkeypatch, gitleaks, [leak("pay.py"), leak(".env"), leak("node_modules/x/y.js")])
    pay, env = gitleaks.Gitleaks().scan(PROJECT, 9)
    assert (pay.file, pay.line, pay.severity, pay.secret) == ("pay.py", 3, Severity.CRITICAL, True)
    assert (env.topic, env.severity) == ("env-file", Severity.MEDIUM)


def test_a_committed_env_file_has_leaked(monkeypatch: pytest.MonkeyPatch):
    answer(monkeypatch, gitleaks, [leak(".env")])
    found = gitleaks.Gitleaks().scan(Project("shop", Path("/shop"), from_git=True), 9)
    assert (found[0].topic, found[0].severity) == ("secret-in-code", Severity.CRITICAL)


@pytest.mark.parametrize(
    ("score", "severity"),
    [("9.8", "critical"), ("7.5", "high"), ("5.0", "medium"), ("2.0", "low"), ("", "medium")],
)
def test_osv_severity(monkeypatch: pytest.MonkeyPatch, score: str, severity: str):
    answer(monkeypatch, osv, osv_answer(score, fixed_in("1.0")))
    assert first_problem().severity == severity


def test_osv_names_the_version_that_fixes_everything(monkeypatch: pytest.MonkeyPatch):
    answer(monkeypatch, osv, osv_answer("9.8", fixed_in("0.12.3"), fixed_in("2.2.5", "2.10.1")))
    assert first_problem().advice == "Upgrade flask to 2.10.1 or newer."


def test_osv_admits_when_there_is_no_fix(monkeypatch: pytest.MonkeyPatch):
    answer(monkeypatch, osv, osv_answer("9.8", fixed_in("1.0"), fixed_in()))
    assert "no fix yet" in first_problem().advice
    answer(monkeypatch, osv, osv_answer("9.8", fixed_in()))
    assert "Look for a replacement" in first_problem().advice


@pytest.mark.parametrize("kind", [gitleaks.Gitleaks, opengrep.Opengrep, osv.Osv])
def test_a_missing_program_is_reported(kind: type[Scanner]):
    with pytest.raises(ScannerMissing, match="paraxyte setup tools"):
        kind({"program": "/nowhere/program"}).scan(PROJECT, 9)
