from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from paraxyte.reporters.browser import Browser, render
from paraxyte.reporters.terminal import Terminal
from paraxyte.schemas import Budget, CodeLine, Explanation, Issue, Note, Report, Severity, Skipped
from paraxyte.wording import verdict
from tests.fakes import finding

TEXT = Explanation("problem", "risk", "fix", "example", "Pay for a vault")


def make(budget: Budget = Budget.FREE, skipped: bool = False, **changes) -> Report:
    issues = [Issue(finding(**changes), ("fake",), "x = '<img src=x>'", TEXT)] if changes else []
    missed = [Skipped("osv", "packages", "no internet")] if skipped else []
    return Report("shop", datetime(2026, 1, 2, 3, 4, tzinfo=UTC), budget, issues, missed, ["ruff"])


def test_text_from_the_project_cannot_become_part_of_the_page():
    page = render(make(title="<b onclick=x>", file="<i>.py"))
    assert "<img" not in page and "<b onclick" not in page and "<i>" not in page


def test_the_page_asks_for_nothing_from_outside():
    page = render(make(title="A hole"))
    assert "default-src 'none'" in page
    assert page.count("url(") == page.count("url(data:") + page.count("url(#")
    assert "http://" not in page and "https://" not in page and "<script" not in page


def test_every_issue_can_be_picked_without_scripts():
    report = make(title="A hole")
    page = render(replace(report, issues=report.issues * 3))
    for number in (1, 2, 3):
        assert f'id="issue-{number}"' in page and f"#issue-{number}:target" in page
        assert f'href="#issue-{number}"' in page and f'<article class="pick pick-{number}' in page


def test_a_file_with_an_issue_is_drawn():
    report = make(line=2)
    drawn = render(replace(report, shapes={"app.py": [CodeLine(0, 20), CodeLine(4, 30)]}))
    assert 'class="lifted"' in drawn and 'class="lifted"' not in render(report)


def test_paid_options_only_when_the_budget_allows():
    assert "Pay for a vault" not in render(make(title="A hole"))
    assert "Pay for a vault" in render(make(Budget.SOME, title="A hole"))


@pytest.mark.parametrize(
    ("report", "words"),
    [
        (make(severity=Severity.CRITICAL), "Fix 1 critical issue first"),
        (make(severity=Severity.HIGH), "Fix 1 serious issue first"),
        (make(severity=Severity.LOW), "No serious issues found."),
        (make(skipped=True), "but not everything was checked"),
    ],
)
def test_verdict(report: Report, words: str):
    assert words in verdict(report)
    assert words in render(report)


def test_checks_that_did_not_run_are_named_at_the_top(capsys: pytest.CaptureFixture[str]):
    report, named = make(skipped=True, severity=Severity.HIGH), "1 check did not run: packages (osv)."
    Terminal().show(report)
    shown = capsys.readouterr().out
    for text in (shown, render(report)):
        assert text.index(named) < text.rindex("app.py")
    assert "did not run" not in render(make(severity=Severity.HIGH))


def test_terminal_shows_what_was_skipped_and_cleans_control_codes(capsys: pytest.CaptureFixture[str]):
    Terminal().show(make(skipped=True, file="\x1b[2Jevil.py"))
    shown = capsys.readouterr().out
    assert "Not checked: packages (osv). no internet" in shown
    assert "\x1b" not in shown


def test_notes_are_shown_and_do_not_change_the_verdict(capsys: pytest.CaptureFixture[str]):
    report = replace(make(), notes=[Note("osv", "checked <mcp> 2.4.1")])
    Terminal().show(report)
    assert "checked <mcp> 2.4.1" in capsys.readouterr().out
    assert "checked &lt;mcp&gt; 2.4.1" in render(report)
    assert verdict(report) == "No serious issues found."


def test_browser_saves_the_page_and_opens_it(own_home: Path, monkeypatch: pytest.MonkeyPatch):
    opened: list[str] = []
    monkeypatch.setattr("webbrowser.open", opened.append)
    Browser({"open": False}).show(make())
    assert not opened
    Browser().show(make())
    saved = own_home / "reports" / "shop-20260102-030400.html"
    assert saved.exists() and opened == [saved.as_uri()]
