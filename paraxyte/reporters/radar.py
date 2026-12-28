"""Works out the picture in the browser report: a radar floor, with the file floating above it.

It only turns numbers into SVG paths, so nothing here can carry text from the project into the page."""
from __future__ import annotations

from math import ceil, cos, radians, sin

from paraxyte.schemas import CodeLine, Issue, Report, Severity, Spot

Point = tuple[float, float]

CENTRE = (300, 429)             # of the floor, in a picture of 600 by 614
TILT = 0.55                     # how flat the floor looks
ARC = 142                       # dots stay this many degrees from the front, clear of the file
RADIUS = {Severity.CRITICAL: 110, Severity.HIGH: 162, Severity.MEDIUM: 214, Severity.LOW: 264}
ROOM = {Severity.CRITICAL: 18, Severity.HIGH: 26, Severity.MEDIUM: 34, Severity.LOW: 42}
SIZE = {Severity.CRITICAL: 9, Severity.HIGH: 7, Severity.MEDIUM: 6, Severity.LOW: 5}
ROWS = 85                       # a longer file is squeezed into this many lines
COLUMNS = 80
LIFT = 30                       # how far a picked line comes forward
DIAL = 15                       # pieces in the ring around a count


def floor(radius: float, degrees: float) -> Point:
    """A point on the radar. 0 degrees faces the reader."""
    angle = radians(degrees)
    return CENTRE[0] + radius * sin(angle), CENTRE[1] + radius * cos(angle) * TILT


def sheet(across: float, down: float, forward: float = 0) -> Point:
    """A point on the floating file, from 0 to 1 each way."""
    x = CENTRE[0] + (across - 0.5) * 212 - forward * 0.8
    return x, 66 + down * 262 - (across - 0.5) * 65 + forward * 0.35


def path(*points: Point) -> str:
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def frame(forward: float = 0) -> str:
    """The edge of the floating file."""
    corners = [(-0.05, -0.035), (1.05, -0.035), (1.05, 1.035), (-0.05, 1.035)]
    return path(*(sheet(across, down, forward) for across, down in corners)) + "Z"


def rim() -> str:
    """The broken ring around the radar."""
    pieces = [(floor(288, at + 1.5), floor(288, at + 10.5)) for at in range(0, 360, 12)]
    return "".join(
        f"{path(a)}A288 {288 * TILT:.1f} 0 0 0 {b[0]:.1f} {b[1]:.1f}" for a, b in pieces
    )


def dial(count: int, total: int) -> str:
    """The lit part of the ring around a count."""
    lit = ceil(DIAL * count / total) if total else 0
    return "".join(slice_of_dial(piece) for piece in range(lit))


def slice_of_dial(piece: int) -> str:
    a, b = (radians(piece * 360 / DIAL + edge) for edge in (2, 22))
    start, end = ((100 + 84 * sin(angle), 100 - 84 * cos(angle)) for angle in (a, b))
    return f"{path(start)}A84 84 0 0 1 {end[0]:.1f} {end[1]:.1f}"


def text_lines(shape: list[CodeLine]) -> str:
    """Every line of the file as a stroke, without the text."""
    step = lines_per_row(shape)
    groups = [shape[at:at + step] for at in range(0, len(shape), step)]
    longest = [max(group, key=lambda line: line.length) for group in groups]
    return "".join(
        path(*stroke(line, row / rows_shown(shape))) for row, line in enumerate(longest) if line.length
    )


def lines_per_row(shape: list[CodeLine]) -> int:
    return ceil(len(shape) / ROWS) or 1


def rows_shown(shape: list[CodeLine]) -> int:
    """A short file fills only the top of the sheet, so its lines are not far apart."""
    return max(40, ceil(len(shape) / lines_per_row(shape)))


def stroke(line: CodeLine, down: float, forward: float = 0) -> tuple[Point, Point]:
    start = min(line.indent / COLUMNS, 0.9)
    end = min(1.0, start + max(line.length, 6) / COLUMNS)
    return sheet(start, down, forward), sheet(end, down, forward)


def stroke_of(issue: Issue, report: Report, forward: float) -> tuple[Point, Point] | None:
    """The line an issue is on, or nothing when it is about the file as a whole."""
    number, shape = issue.finding.line, report.shapes.get(issue.finding.file, [])
    if not 0 < number <= len(shape):
        return None
    row = (number - 1) // lines_per_row(shape)
    return stroke(shape[number - 1], row / rows_shown(shape), forward)


def beam(ends: tuple[Point, Point], dot: Point) -> str:
    """A bent line from the nearest end of the picked line to the dot."""
    x, y = ends[0] if dot[0] < CENTRE[0] else ends[1]
    bend = (dot[0] + (dot[0] - x) * 0.12, y + (dot[1] - y) * 0.35)
    return f"{path((x, y))}Q{bend[0]:.1f} {bend[1]:.1f} {dot[0]:.1f} {dot[1]:.1f}"


def spots(report: Report) -> list[Spot | None]:
    """One for each issue, in the same order. Nothing for those that no longer fit on their ring."""
    places = dict.fromkeys(Severity, 0)
    drawn: list[Spot | None] = []
    for issue in report.issues:
        severity = issue.finding.severity
        shown = min(report.count(severity), ROOM[severity])
        drawn.append(spot(issue, places[severity], shown, report) if places[severity] < shown else None)
        places[severity] += 1
    return drawn


def spot(issue: Issue, place: int, shown: int, report: Report) -> Spot:
    severity = issue.finding.severity
    dot = floor(RADIUS[severity], -ARC + 2 * ARC * (place + 0.5) / shown)
    line, lifted = stroke_of(issue, report, 10), stroke_of(issue, report, LIFT)
    return Spot(
        x=round(dot[0], 1),
        y=round(dot[1], 1),
        size=SIZE[severity],
        line=path(*line) if line else "",
        lifted=path(*lifted) if lifted else "",
        beam=beam(lifted or (sheet(-0.05, 1.035), sheet(1.05, 1.035)), dot),
    )
