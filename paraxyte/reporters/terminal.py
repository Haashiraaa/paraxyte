"""Prints a short summary in the terminal."""
from __future__ import annotations

import os
import sys

from haashi.utility import Colors

from paraxyte.reporters.base import Reporter
from paraxyte.schemas import Issue, Report, Severity
from paraxyte.wording import not_read, not_run, verdict, where

COLOURS = {
    Severity.CRITICAL: Colors.BRIGHT_RED,
    Severity.HIGH: Colors.RED,
    Severity.MEDIUM: Colors.YELLOW,
    Severity.LOW: Colors.BRIGHT_BLACK,
}


class Terminal(Reporter):
    name = "terminal"

    def show(self, report: Report) -> None:
        print(f"\n{paint(verdict(report), Colors.BOLD)}")
        if report.skipped:
            print(paint(not_run(report.skipped), Colors.YELLOW))
        if report.unread:
            print(paint(not_read(report), Colors.YELLOW))
        print()
        for issue in report.issues:
            print(issue_line(issue))
        for skipped in report.skipped:
            print(f"\nNot checked: {skipped.checks} ({skipped.scanner}). {printable(skipped.reason)}")
        for line in report.advice:
            print(f"\n{line}")
        for note in report.notes:
            print(f"\n{printable(note.text)}")


def issue_line(issue: Issue) -> str:
    finding = issue.finding
    label = paint(f"{finding.severity.value:<9}", COLOURS[finding.severity])
    return f"{label} {printable(finding.title)}\n{'':<10}{printable(where(finding))}"


def printable(text: str) -> str:
    """File names and messages come from the project, and could hold codes that control the terminal."""
    return "".join(char if char.isprintable() else "?" for char in text)


def paint(text: str, colour: str) -> str:
    plain = not sys.stdout.isatty() or "NO_COLOR" in os.environ
    return text if plain else Colors.colored(text, colour)
