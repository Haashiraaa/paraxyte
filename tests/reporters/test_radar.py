from __future__ import annotations

from datetime import UTC, datetime

from paraxyte.reporters import radar
from paraxyte.schemas import Budget, CodeLine, Explanation, Issue, Report, Severity
from tests.fakes import finding

LONG = [CodeLine(0, 30)] * 1000


def report(count: int, shape: list[CodeLine], **changes) -> Report:
    issue = Issue(finding(**changes), ("fake",), "", Explanation("", "", ""))
    now = datetime(2026, 1, 2, tzinfo=UTC)
    return Report("shop", now, Budget.FREE, [issue] * count, shapes={"app.py": shape})


def test_more_serious_issues_are_nearer_the_centre():
    radii = [radar.RADIUS[severity] for severity in Severity]
    assert radii == sorted(radii)


def test_a_full_ring_leaves_the_rest_to_the_list():
    room = radar.ROOM[Severity.CRITICAL]
    drawn = radar.spots(report(room + 5, LONG, severity=Severity.CRITICAL))
    assert len(drawn) == room + 5 and drawn[room:] == [None] * 5
    dots = {(spot.x, spot.y) for spot in drawn if spot}
    assert len(dots) == room


def test_the_last_line_of_a_long_file_stays_on_the_sheet():
    (spot,) = radar.spots(report(1, LONG, line=1000))
    assert spot and float(spot.line.split("L")[0].split()[1]) <= radar.sheet(0, 1, 10)[1]
    assert radar.text_lines(LONG).count("M") <= radar.ROWS


def test_an_issue_without_a_line_still_has_a_dot_and_a_beam():
    for line in (0, 5000):
        (spot,) = radar.spots(report(1, LONG, line=line))
        assert spot and spot.beam and not spot.line and not spot.lifted


def test_the_dial_never_hides_a_small_count():
    assert radar.dial(1, 500).count("M") == 1
    assert radar.dial(5, 5).count("M") == radar.DIAL
    assert radar.dial(0, 0) == ""
