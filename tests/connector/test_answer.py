from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from paraxyte.connector.answer import MAX_ISSUES, to_answer
from paraxyte.schemas import Budget, Explanation, Issue, Note, Report
from tests.fakes import FINDING

ISSUE = Issue(FINDING, ("a", "b"), "", Explanation("problem", "risk", "fix", paid_option="vault"))


def answer(budget: Budget, count: int = 1) -> dict:
    return to_answer(Report("shop", datetime.now(UTC), budget, [ISSUE] * count), Path("report.html"))


def test_paid_options_follow_the_budget():
    assert "paid_option" not in answer(Budget.FREE)["issues"][0]
    assert answer(Budget.SOME)["issues"][0]["paid_option"] == "vault"


def test_a_long_list_is_cut_and_says_so():
    long = answer(Budget.FREE, MAX_ISSUES + 3)
    assert len(long["issues"]) == MAX_ISSUES
    assert long["less_serious_issues_left_out"] == 3


def test_empty_values_are_left_out():
    assert "code" not in answer(Budget.FREE)["issues"][0]


def test_claude_gets_the_notes():
    report = Report("shop", datetime.now(UTC), Budget.FREE, [], notes=[Note("osv", "checked mcp 2.4.1")])
    assert to_answer(report, Path("report.html"))["good_to_know"] == ["checked mcp 2.4.1"]
