from __future__ import annotations

from datetime import UTC, datetime

from paraxyte.reporters.scene import ROWS, scene
from paraxyte.schemas import Budget, CodeLine, Explanation, Issue, Report, Severity
from tests.fakes import finding


def report(shape: list[CodeLine], *issues: dict[str, object]) -> Report:
    found = [Issue(finding(**changes), ("fake",), "", Explanation("", "", "")) for changes in issues]
    return Report("shop", datetime(2026, 1, 2, tzinfo=UTC), Budget.FREE, found, shapes={"app.py": shape})


def test_every_issue_points_at_its_file_and_line():
    drawn = scene(report([CodeLine(0, 20), CodeLine(4, 30)], {"line": 2, "severity": Severity.LOW}, {"file": "b.py"}))
    assert [file["name"] for file in drawn["files"]] == ["app.py", "b.py"]
    assert drawn["files"][0]["rows"] == [(0, 20), (4, 30)] and drawn["files"][1]["rows"] == []
    assert drawn["issues"][0] == {"file": 0, "row": 1, "severity": "low"}
    assert drawn["issues"][1]["file"] == 1


def test_a_long_file_is_squeezed_and_its_last_line_still_has_a_row():
    drawn = scene(report([CodeLine(0, 30)] * 1000, {"line": 1000}, {"line": 1}))
    rows = len(drawn["files"][0]["rows"])
    assert rows <= ROWS
    assert [issue["row"] for issue in drawn["issues"]] == [rows - 1, 0]


def test_an_issue_without_a_line_has_no_row():
    assert [i["row"] for i in scene(report([CodeLine(0, 5)], {"line": 0}, {"line": 5000}))["issues"]] == [-1, -1]


def test_a_page_of_a_site_is_named_without_the_site():
    pages = ("https://shop.test", "https://shop.test/.env", "http://localhost:8443/")
    drawn = scene(report([], *({"file": page, "line": 0} for page in pages)))
    assert [file["name"] for file in drawn["files"]] == ["shop.test", "/.env", "localhost:8443/"]
