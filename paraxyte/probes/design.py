"""Design: can people read the page and use it, on a phone and on a computer, and does it look like one whole?

The home page is opened in a real browser, as a visitor would. Nothing is clicked or filled in."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Iterator
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Any

from paraxyte.browser.visit import view_page
from paraxyte.probes.base import Probe
from paraxyte.schemas import (
    Category,
    DesignProblem,
    DesignRule,
    DesignSettings,
    Finding,
    PageView,
    Server,
    Severity,
)
from paraxyte.wording import plural

RULES = Path(__file__).parent / "design.toml"
MOST_FONTS, MOST_SIZES = 3, 8       # more than this on one page rarely looks planned
ALIKE = 12                          # how far apart two colors can be and still look the same to most people
FEW = 3                             # pairs of colors that look alike before it is worth saying


@lru_cache
def load_rules() -> dict[str, DesignRule]:
    rows = tomllib.loads(RULES.read_text(encoding="utf-8"))
    return {name: DesignRule.model_validate(row) for name, row in rows.items()}


class Design(Probe):
    name = "design"
    checks = "design and accessibility"
    settings_model = DesignSettings
    settings: DesignSettings

    def look(self, server: Server, timeout: int) -> list[Finding]:
        views = view_page(server.home.url, timeout, self.settings.program)
        found = [self._to_finding(problem, server.home.url) for view in views for problem in problems(view)]
        # the same problem on both screens is one problem
        return list({finding.topic: finding for finding in reversed(found)}.values())

    def _to_finding(self, problem: DesignProblem, url: str) -> Finding:
        category = Category.BUGS if problem.topic == "script-error" else Category.DESIGN
        return Finding(
            self.name, problem.topic, problem.topic, problem.title, problem.severity, category, url,
            advice=problem.advice, sample=problem.sample,
        )


def problems(view: PageView) -> Iterator[DesignProblem]:
    yield from (accessibility(rule) for rule in view.broken_rules)
    yield from fit(view)
    yield from working(view)
    if view.size.name == "computer":
        yield from one_style(view)


def accessibility(broken: dict[str, Any]) -> DesignProblem:
    """Never above medium: these keep people out, but they are not holes in the security."""
    name, spots = broken["id"], broken["nodes"]
    known = load_rules().get(name)
    count = plural(len(spots), known.noun) if known and known.noun else ""
    return DesignProblem(
        topic=f"{known.topic}:{name}" if known else f"accessibility:{name}",
        title=known.title.format(count=count) if known else broken["help"],
        severity=Severity.MEDIUM if broken["impact"] in ("critical", "serious") else Severity.LOW,
        sample=spots[0]["html"][:200] if spots else "",
        advice=contrast_advice(spots) if name == "color-contrast" else "",
    )


def contrast_advice(spots: list[dict[str, Any]]) -> str:
    data = next((check.get("data") or {} for spot in spots for check in spot["any"]), {})
    if "contrastRatio" not in data:
        return ""
    return (
        f"Make the text darker or the background lighter, or the other way round. The first one is {data['fgColor']} "
        f"on {data['bgColor']}, a contrast of {data['contrastRatio']}. It needs {data['expectedContrastRatio']}."
    )


def fit(view: PageView) -> Iterator[DesignProblem]:
    if view.size.name == "phone" and not view.made_for_phones:
        yield DesignProblem(topic="not-for-phones", title="Phones show the page as a tiny copy of the big one",
                      severity=Severity.MEDIUM)
    elif view.needed > view.size.width + 1:
        yield DesignProblem(
            topic="too-wide", title=f"The page is wider than a {view.size.name} screen, so people must scroll sideways",
            severity=Severity.MEDIUM, sample=view.wide[-1] if view.wide else "",
        )
    if view.small:
        yield DesignProblem(topic="small-text", title=f"{plural(len(view.small), 'text')} smaller than 12 pixels",
                      sample=view.small[0])


def working(view: PageView) -> Iterator[DesignProblem]:
    if view.broken:
        yield DesignProblem("broken-picture", f"{plural(len(view.broken), 'picture')} missing from the page",
                            Severity.MEDIUM, view.broken[0])
    if view.errors:
        yield DesignProblem(topic="script-error", title=f"{plural(len(view.errors), 'error')} in the page's scripts",
                      severity=Severity.MEDIUM, sample=view.errors[0])


def one_style(view: PageView) -> Iterator[DesignProblem]:
    """Signs that a page was put together without a plan for its looks."""
    if len(view.fonts) > MOST_FONTS:
        yield DesignProblem(topic="many-fonts", title=f"{len(view.fonts)} different fonts on one page",
                      sample=", ".join(view.fonts))
    if len(view.sizes) > MOST_SIZES:
        sizes = sorted(view.sizes, key=lambda size: float(size.removesuffix("px")))
        yield DesignProblem(topic="many-sizes", title=f"{len(sizes)} different text sizes on one page",
                      sample=", ".join(sizes))
    pairs = look_alikes(list(view.colors))
    if len(pairs) >= FEW:
        yield DesignProblem(topic="look-alike-colors", title=f"{len(pairs)} pairs of colors that look the same but are not",
                      sample=", ".join(f"{one} and {other}" for one, other in pairs[:5]))


def look_alikes(colors: list[str]) -> list[tuple[str, str]]:
    solid = [rgb for color in colors if (rgb := to_rgb(color))]
    return [(to_hex(one), to_hex(other)) for one, other in combinations(dict.fromkeys(solid), 2)
            if 0 < distance(one, other) <= ALIKE]


Rgb = tuple[int, int, int]


def to_rgb(color: str) -> Rgb | None:
    """Only colors you cannot see through: the others depend on what is behind them."""
    found = re.fullmatch(r"rgb\((\d+), (\d+), (\d+)\)", color)
    return (int(found[1]), int(found[2]), int(found[3])) if found else None


def to_hex(color: Rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*color)


def distance(one: Rgb, other: Rgb) -> float:
    return sum((a - b) ** 2 for a, b in zip(one, other, strict=True)) ** 0.5
