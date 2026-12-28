"""The scanners together, on an app where every mistake is known."""
from __future__ import annotations

import tomllib
from datetime import UTC, datetime

import pytest

import paraxyte.explainers
import paraxyte.scanners  # noqa: F401
from paraxyte.engine.run import check
from paraxyte.explainers.base import Explainer
from paraxyte.programs.locate import locate
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Project

NAMES = ("opengrep", "bandit", "ruff")
OPENGREP = locate("opengrep")       # found here, as each test gets an empty home folder


@pytest.mark.skipif(not OPENGREP, reason="opengrep is not installed: run `paraxyte setup tools`")
def test_finds_every_planted_mistake_and_nothing_else(practice: Project):
    # neither may hide files from the check
    (practice.root / ".semgrepignore").write_text("*.py\n")
    (practice.root / ".gitignore").write_text("*.py\n")
    settings = {"opengrep": {"program": OPENGREP}}
    scanners = [Scanner.get(name)(settings.get(name)) for name in NAMES]
    report = check(practice, scanners, Explainer.get("standard")(), Budget.FREE, 120, datetime.now(UTC))
    lines = (practice.root / "shop.py").read_text().splitlines()
    expected = tomllib.loads((practice.root / "expected.toml").read_text())
    planted = {
        (topic, number)
        for topic, text in expected.items()
        for number, line in enumerate(lines, 1)
        if text in line
    }
    assert not report.skipped
    assert {(i.finding.topic, i.finding.line) for i in report.issues} == planted
