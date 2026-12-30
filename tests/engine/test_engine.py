from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

import paraxyte.explainers  # noqa: F401
from paraxyte.engine.merge import merge
from paraxyte.engine.run import check
from paraxyte.engine.snippets import HIDDEN, read_shape, read_snippet
from paraxyte.explainers.base import Explainer
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, CodeLine, Project, Report, Severity
from tests.fakes import FINDING, Crashes, Fails, Finds, finding


def report(root: Path, *scanners: Scanner) -> Report:
    standard = Explainer.get("standard")()
    return check(Project("shop", root), scanners, standard, Budget.FREE, 5, datetime.now(UTC))


def test_same_problem_from_two_scanners_is_one_issue():
    worse = finding(scanner="other", severity=Severity.CRITICAL)
    elsewhere = finding(line=2)
    assert merge([elsewhere, FINDING, worse]) == [(worse, ("fake", "other")), (elsewhere, ("fake",))]


def test_a_scanner_that_did_not_run_is_named(tmp_path: Path, own_home: Path):
    result = report(tmp_path, Finds(), Fails(), Crashes())
    assert result.ran == ["test-finds"]
    assert [skipped.scanner for skipped in result.skipped] == ["test-fails", "test-crashes"]
    assert result.skipped[0].reason == "no internet"
    assert list((own_home / "logs").iterdir())


def test_a_line_with_a_secret_is_shown_by_no_issue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "app.py").write_text('connect("hunter2")\n')
    monkeypatch.setattr(Finds, "found", (FINDING, finding(topic="secret-in-code", secret=True)))
    assert "hunter2" not in repr(report(tmp_path, Finds()))


def test_snippet_stays_inside_the_project(tmp_path: Path):
    root = tmp_path / "shop"
    root.mkdir()
    (tmp_path / "private.txt").write_text("private")
    (root / "app.py").symlink_to(tmp_path / "private.txt")
    assert read_snippet(root, FINDING, set()) == ""
    assert read_snippet(root, finding(file="../private.txt"), set()) == ""


def test_snippet_of_a_missing_line_or_file(tmp_path: Path):
    (tmp_path / "app.py").write_text("  x = 1\n")
    assert read_snippet(tmp_path, FINDING, set()) == "x = 1"
    assert read_snippet(tmp_path, finding(line=9), set()) == ""
    assert read_snippet(tmp_path, finding(file="gone.py"), set()) == ""


def test_the_shape_of_a_file_holds_no_text_and_hides_secrets(tmp_path: Path):
    (tmp_path / "app.py").write_text('key = "hunter2"\n\n    x = 1\n')
    shape = read_shape(tmp_path, "app.py", {("app.py", 1)})
    assert shape == [HIDDEN, CodeLine(0, 0), CodeLine(4, 5)]
    assert read_shape(tmp_path, "../app.py", set()) == []


def test_a_report_has_the_shape_of_each_file_with_an_issue(tmp_path: Path):
    (tmp_path / "app.py").write_text("x = 1\n")
    (tmp_path / "fine.py").write_text("x = 1\n")
    assert report(tmp_path, Finds()).shapes == {"app.py": [CodeLine(0, 5)]}


def test_only_a_secret_counts_in_a_test_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    leak = finding(file="tests/keys.py", secret=True)
    monkeypatch.setattr(Finds, "found", (FINDING, finding(file="shop/tests/a.py"), finding(file="test/b.py", line=2), leak))
    result = report(tmp_path, Finds())
    assert [issue.finding.file for issue in result.issues] == ["app.py", "tests/keys.py"]
    assert result.notes[0].text.startswith("2 problems in test folders were left out")
