"""The design probe: its decisions on plain numbers, and a real browser on a server on this computer."""
from __future__ import annotations

import sys
from dataclasses import replace

import pytest

from paraxyte.browser import visit
from paraxyte.browser.visit import SIZES
from paraxyte.exceptions.errors import ScannerMissing
from paraxyte.explainers.standard import load_texts
from paraxyte.probes.design import Design, load_rules, look_alikes, problems
from paraxyte.schemas import Category, Finding, PageView, Severity
from paraxyte.servers.visit import open_server
from tests.servers.design_pages import BAD, GOOD, OLD
from tests.servers.practice import serve

PHONE, COMPUTER = SIZES
CLEAN = PageView(PHONE, 390, 390, True, [], [], [], {"Arial": 9}, {"16px": 9}, {"rgb(0, 0, 0)": 9}, [], [])


def look(html: str, policy: str = "") -> dict[str, Finding]:
    headers = [("Content-Type", "text/html"), *([("Content-Security-Policy", policy)] if policy else [])]
    with serve({"/": (200, headers, html)}) as (address, _):
        try:
            found = Design().look(open_server(address), 15)
        except ScannerMissing as exc:
            pytest.skip(str(exc))
    return {finding.topic.split(":")[0]: finding for finding in found}


def test_every_planted_mistake_is_found():
    found = look(BAD)
    assert found.keys() == {
        "low-contrast", "no-alt-text", "no-label", "no-name", "no-language", "no-title", "no-zoom", "too-wide",
        "small-text", "broken-picture", "script-error", "many-fonts", "many-sizes", "look-alike-colors",
        "small-target",
    }
    assert found["low-contrast"].title == "1 text hard to read against the background"
    assert "#bbbbbb on #ffffff" in found["low-contrast"].advice
    assert "1500px" in found["too-wide"].sample
    assert found["script-error"].category is Category.BUGS
    assert found["too-wide"].category is Category.DESIGN


def test_a_good_page_is_clean_also_with_a_strict_policy():
    assert look(GOOD) == {}
    assert look(GOOD, "default-src 'none'; style-src 'unsafe-inline'") == {}


def test_a_page_that_was_never_made_for_phones():
    assert look(OLD).keys() == {"not-for-phones"}


def topics(view: PageView) -> list[str]:
    return [problem.topic for problem in problems(view)]


def test_limits():
    assert topics(CLEAN) == []
    assert topics(replace(CLEAN, needed=391)) == []
    assert topics(replace(CLEAN, needed=392)) == ["too-wide"]
    fonts = replace(CLEAN, size=COMPUTER, needed=1280, fonts=dict.fromkeys("abc", 1))
    assert topics(fonts) == []
    assert topics(replace(fonts, fonts=dict.fromkeys("abcd", 1))) == ["many-fonts"]


def test_a_rule_without_a_name_of_ours_is_shown_in_axe_words():
    rule = {"id": "aria-roles", "impact": "critical", "help": "ARIA roles must be valid", "nodes": [{"html": "<b>"}]}
    [problem] = problems(replace(CLEAN, broken_rules=[rule]))
    assert (problem.topic, problem.title) == ("accessibility:aria-roles", "ARIA roles must be valid")
    assert problem.severity is Severity.MEDIUM


def test_colors_that_look_alike():
    assert look_alikes(["rgb(34, 34, 34)", "rgb(35, 35, 35)", "rgb(200, 0, 0)", "rgba(34, 34, 35, 0.5)"]) == [
        ("#222222", "#232323")
    ]


def test_every_rule_has_a_text():
    assert {rule.topic for rule in load_rules().values()} <= load_texts().keys()


def test_without_playwright_it_says_what_to_do(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    with pytest.raises(ScannerMissing, match=r"paraxyte\[design\]"):
        visit.view_page("http://localhost", 5)


def test_a_browser_that_is_not_there(monkeypatch: pytest.MonkeyPatch):
    pytest.importorskip("playwright")
    with pytest.raises(ScannerMissing, match="paraxyte setup browser"):
        visit.view_page("http://localhost", 5, program="/no/such/browser")
