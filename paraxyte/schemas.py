"""Shared data types."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, SecretStr

# never the project's own code: installed packages, version history and built files
SKIPPED_FOLDERS = (
    ".git", ".venv", "venv", "env", "node_modules", "__pycache__", ".tox", ".nox",
    "build", "dist", "site-packages",
)


class Severity(StrEnum):
    """Most serious first: the order here is the order in the report."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

    @property
    def rank(self) -> int:
        return list(Severity).index(self)


class Category(StrEnum):
    SECURITY = "security"
    BUGS = "bugs"
    SLOW = "slow code"
    DESIGN = "design"


class Budget(StrEnum):
    """What the person can spend on fixes."""

    FREE = "free"
    SOME = "some"
    FLEXIBLE = "flexible"


class NoSettings(BaseModel):
    """For plug-ins with nothing to set."""


class PluginChoice(BaseModel):
    """A plug-in picked in the settings, with its own settings."""

    name: str
    settings: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class Project:
    name: str
    root: Path
    from_git: bool = False  # every file is known to be in Git, so a secret in it has leaked


@dataclass(frozen=True)
class Page:
    """One answer from a server."""

    url: str
    status: int
    headers: tuple[tuple[str, str], ...]    # names in lower case; one name can come more than once
    text: str

    def headers_named(self, name: str) -> list[str]:
        return [value for found, value in self.headers if found == name]

    def header(self, name: str) -> str:
        return ", ".join(self.headers_named(name))


@dataclass(frozen=True)
class Server:
    url: str                # without a page, as https://shop.com
    home: Page
    yours: bool = False     # the person said it is theirs, or that they may check it


@dataclass(frozen=True)
class Answer:
    """What one command on a server printed, and the number it ended with."""

    text: str
    code: int = 0


@dataclass(frozen=True)
class Machine:
    """What a server said about itself, from the inside."""

    name: str                   # as given to ssh, such as me@shop.com
    admin: bool                 # sudo worked, so everything could be read
    said: dict[str, Answer]     # by the names in paraxyte/servers/look.sh
    address: str = ""           # where the internet finds it; empty when that can't be tested from here

    def text(self, part: str) -> str:
        return self.said[part].text

    def lines(self, part: str) -> list[str]:
        return [line.strip() for line in self.text(part).splitlines() if line.strip()]

    def missing(self, part: str) -> bool:
        """The program that should have answered is not on the server."""
        return self.said[part].code == 127


class PrivateService(BaseModel):
    """A program that only the server itself should talk to."""

    name: str
    port: int
    programs: list[str] = []
    severity: Severity = Severity.HIGH


class ExposedPath(BaseModel):
    """An address that must not work, and how to recognise it when it does."""

    path: str
    title: str
    topic: str
    severity: Severity
    looks_like: str
    status: list[int] = [200]


class SecretForm(BaseModel):
    """What one kind of password or key looks like."""

    name: str
    severity: Severity = Severity.CRITICAL
    looks_like: str


@dataclass(frozen=True)
class ScreenSize:
    name: str
    width: int
    height: int


@dataclass(frozen=True)
class PageView:
    """What a browser measured on one page at one size. The texts are the start of each element's HTML."""

    size: ScreenSize
    width: int                          # what the page thinks the screen's width is
    needed: int                         # the width it takes up
    made_for_phones: bool
    small: list[str]
    broken: list[str]                   # pictures that did not load
    wide: list[str]                     # elements that stick out
    fonts: dict[str, int]               # how often each is used
    sizes: dict[str, int]
    colors: dict[str, int]
    broken_rules: list[dict[str, Any]]  # from axe-core
    errors: list[str]                   # from the page's own scripts


class DesignSettings(BaseModel):
    program: str = ""                   # a browser of your own, such as /usr/bin/chromium


class DesignRule(BaseModel):
    """What one of axe-core's rules is called in the report."""

    topic: str
    title: str
    noun: str = ""


@dataclass(frozen=True)
class DesignProblem:
    topic: str
    title: str
    severity: Severity = Severity.LOW
    sample: str = ""
    advice: str = ""


@dataclass(frozen=True)
class ProjectChoice:
    """A project the person can pick from a list."""

    target: str             # what `fetch()` takes
    about: str


@dataclass(frozen=True)
class Option:
    """One line of a menu."""

    value: str
    label: str
    about: str = ""


@dataclass(frozen=True)
class DeviceCode:
    """What GitHub gives when someone starts to sign in."""

    shown: str              # the person types this one on github.com
    secret: str = field(repr=False)
    interval: int           # seconds between two questions to GitHub
    lasts: int              # seconds


class GithubSignIn(BaseModel):
    """A sign-in made in the browser."""

    access: SecretStr
    renewal: SecretStr      # works once, to get the next sign-in
    expires: datetime       # when `access` ends


@dataclass(frozen=True)
class GithubAccount:
    login: str
    expires: datetime | None = None     # only some tokens say when they end


@dataclass(frozen=True)
class Finding:
    """One problem, as one scanner saw it."""

    scanner: str
    rule: str
    topic: str              # what it is about; findings on one line with one topic are the same issue
    title: str
    severity: Severity
    category: Category
    file: str               # relative to the project, or an address on a server
    line: int = 0           # 0 when the problem is in the file as a whole
    advice: str = ""        # a fix only the scanner can know, such as the version to upgrade to
    secret: bool = False    # the line holds a secret, so it must never be shown
    sample: str = ""        # on a server: the piece of the page that it is about


@dataclass(frozen=True)
class Explanation:
    problem: str
    risk: str
    fix: str
    example: str = ""
    paid_option: str = ""   # a stronger fix that costs money, shown only when the budget allows it


@dataclass(frozen=True)
class Issue:
    """What the report shows: a finding, who else found it, its code and its explanation."""

    finding: Finding
    found_by: tuple[str, ...]
    snippet: str
    explanation: Explanation


@dataclass(frozen=True)
class CodeLine:
    """The shape of a line of code, without its text."""

    indent: int
    length: int             # 0 for an empty line


@dataclass(frozen=True)
class Skipped:
    """A check that did not run. The report must say so, or silence would look like a clean result."""

    scanner: str
    checks: str
    reason: str


@dataclass(frozen=True)
class Note:
    """Something to know about how a check was done. Not a problem."""

    scanner: str
    text: str


@dataclass(frozen=True)
class Language:
    """A programming language that the project uses."""

    name: str
    files: int
    checked: bool       # a scanner reads it


@dataclass(frozen=True)
class Report:
    """`project` is a server's address when `live` is true."""

    project: str
    checked_at: datetime
    budget: Budget
    issues: list[Issue] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)
    ran: list[str] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    languages: list[Language] = field(default_factory=list)     # the most used first
    advice: list[str] = field(default_factory=list)             # what to do about the languages nobody checked
    live: bool = False
    inside: bool = False    # a live one that was looked at from the inside
    shapes: dict[str, list[CodeLine]] = field(default_factory=dict)     # of each file with an issue

    @property
    def unread(self) -> list[Language]:
        return [language for language in self.languages if not language.checked]

    def count(self, severity: Severity) -> int:
        return sum(issue.finding.severity is severity for issue in self.issues)


class Change(BaseModel):
    """Replaces one piece of text in one file."""

    file: str = Field(description="path inside the project")
    old: str = Field(description="the exact text to replace; it must be in the file exactly once")
    new: str = Field(description="the text to put in its place")


@dataclass(frozen=True)
class TestRun:
    __test__ = False        # not a test class for pytest to collect

    passed: bool | None     # None when they did not run
    detail: str


@dataclass(frozen=True)
class FixResult:
    solved: list[Finding]
    added: list[Finding]
    left: list[Finding]     # still there, in the files that were changed
    tests_before: TestRun
    tests_after: TestRun
    skipped: list[Skipped]

    @property
    def works(self) -> bool:
        """Solved something, caused nothing, and the tests pass. Less than that is not called working."""
        return bool(self.solved) and not self.added and self.tests_after.passed is True
