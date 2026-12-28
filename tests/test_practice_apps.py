"""The scanners together, on apps where every mistake is known."""
from __future__ import annotations

import shutil
import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

import paraxyte.explainers
import paraxyte.scanners  # noqa: F401
from paraxyte.engine.run import check
from paraxyte.explainers.base import Explainer
from paraxyte.programs.locate import locate
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Project

NAMES = ("opengrep", "bandit", "ruff")
PRACTICE_APPS = Path(__file__).parent / "practice_apps"
OPENGREP = locate("opengrep")       # found here, as each test gets an empty home folder


APPS = sorted(path.name for path in PRACTICE_APPS.iterdir())


def lines_of(root: Path) -> list[tuple[str, int, str]]:
    return [
        (path.relative_to(root).as_posix(), number, line)
        for path in root.rglob("*.py")
        for number, line in enumerate(path.read_text().splitlines(), 1)
    ]


def planted(root: Path) -> set[tuple[str, str, int]]:
    expected = tomllib.loads((root / "expected.toml").read_text())
    texts = [(topic, [text] if isinstance(text, str) else text) for topic, text in expected.items()]
    found = {
        (topic, file, number)
        for topic, marks in texts
        for file, number, line in lines_of(root)
        if any(mark in line for mark in marks)
    }
    assert len(found) == sum(len(marks) for _, marks in texts), "expected.toml no longer fits the app"
    return found


@pytest.mark.skipif(not OPENGREP, reason="opengrep is not installed: run `paraxyte setup tools`")
@pytest.mark.parametrize("app", APPS)
def test_finds_every_planted_mistake_and_nothing_else(tmp_path: Path, app: str):
    root = (tmp_path / app).resolve()
    shutil.copytree(PRACTICE_APPS / app, root)
    # neither may hide files from the check
    (root / ".semgrepignore").write_text("*.py\n")
    (root / ".gitignore").write_text("*.py\n")
    settings = {"opengrep": {"program": OPENGREP}}
    scanners = [Scanner.get(name)(settings.get(name)) for name in NAMES]
    explainer = Explainer.get("standard")()
    report = check(Project(app, root), scanners, explainer, Budget.FREE, 120, datetime.now(UTC))
    assert not report.skipped
    assert {(i.finding.topic, i.finding.file, i.finding.line) for i in report.issues} == planted(root)
