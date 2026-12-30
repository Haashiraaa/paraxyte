from __future__ import annotations

import re
from base64 import b64encode
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

import pytest

from paraxyte.reporters.browser import Browser, render
from paraxyte.reporters.terminal import Terminal
from paraxyte.schemas import Budget, Explanation, Issue, Language, Note, Report, Severity, Skipped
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
    assert "http://" not in page and "https://" not in page


def test_only_our_own_script_may_run():
    page = render(make(title="A hole", file="</script><script>evil()</script>.py"))
    allowed = re.findall(r"script-src '([^']+)'", page)
    script = re.findall(r"<script>(.*?)</script>", page, re.DOTALL)
    assert len(script) == 1 and "evil" not in script[0]
    assert allowed == [f"sha256-{b64encode(sha256(script[0].encode()).digest()).decode()}"]


def test_every_issue_can_be_picked_without_scripts():
    report = make(title="A hole")
    page = render(replace(report, issues=report.issues * 3))
    for number in (1, 2, 3):
        assert f'id="issue-{number}"' in page and f"#issue-{number}:target" in page
        assert f'href="#issue-{number}"' in page and f'<article class="pick pick-{number}' in page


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


def test_a_language_that_nobody_checked_is_named(capsys: pytest.CaptureFixture[str]):
    report = replace(make(), languages=[Language("Python", 3, True), Language("Go", 1, False)], advice=["Add <one>"])
    Terminal().show(report)
    said, page = capsys.readouterr().out, render(report)
    assert verdict(report) == "No serious issues found, but not everything was checked."
    assert "Not checked for mistakes: Go (1 file)." in said and "Add <one>" in said
    assert "Not checked for mistakes: Go (1 file)." in page and "Add &lt;one&gt;" in page
    assert "Languages that were checked: Python." in page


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


KEEP_TITLE_HEIGHTS = """window.heights = [];
const write = CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText = function (text, x, y) { window.heights.push(y); write.call(this, text, x, y); };"""
# wait_for_function would need eval, which the page's own rules forbid
HIGHEST_TITLE = """new Promise(done => {
  const look = () => window.heights.length ? done(Math.min(...window.heights)) : setTimeout(look, 20);
  look();
})"""


def test_our_script_runs_in_a_real_browser_and_the_projects_text_does_not(tmp_path: Path):
    """A wrong hash would leave the picture empty without a word, so only a browser can tell."""
    playwright = pytest.importorskip("playwright.sync_api")
    evil = make(title="</script><script>window.evil = 1</script>", file="<img src=x onerror=window.evil=1>")
    page_file = tmp_path / "report.html"
    page_file.write_text(render(replace(evil, issues=evil.issues * 3)), encoding="utf-8")
    with playwright.sync_playwright() as started:
        try:
            browser = started.chromium.launch()
        except playwright.Error as exc:
            pytest.skip(str(exc))
        page = browser.new_page(viewport={"width": 1585, "height": 740})
        page.add_init_script(KEEP_TITLE_HEIGHTS)
        page.goto(page_file.as_uri())
        assert page.evaluate(HIGHEST_TITLE) >= 14          # the name of the file is not cut off
        assert page.locator("article:visible .place").inner_text() == "1 of 3"
        page.locator("article:visible .step").last.click()
        page.locator(".row-2[aria-current=true]").wait_for()
        assert page.locator("article:visible .place").inner_text() == "2 of 3"
        assert page.evaluate("window.evil") is None
        browser.close()


def test_every_level_has_a_color_of_its_own():
    """The picture reads the same ones, so it needs all of them, written as #rrggbb."""
    screen, paper = render(make(title="A hole")).split("@media print", 1)
    for styles in (screen, paper):
        colors = [re.findall(rf"--{level.value}: (#[0-9a-f]{{6}});", styles) for level in Severity]
        assert [len(found) for found in colors] == [1] * len(Severity)
        assert len({found[0] for found in colors}) == len(Severity)
