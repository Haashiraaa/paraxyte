"""Lets the person pick one of a source's projects."""
from __future__ import annotations

import sys

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import ProjectChoice
from paraxyte.sources.base import Source

SHOWN = 20


def pick(source: Source) -> str:
    """The project chosen from the list, or typed in full."""
    if not sys.stdin.isatty():
        raise SourceError("say which project to check, as owner/name.")
    choices = source.choices()
    for number, choice in enumerate(choices[:SHOWN], 1):
        print(f"{number:>3}  {choice.target}  ({choice.about})")
    if len(choices) > SHOWN:
        print(f"     Only the {SHOWN} changed most recently are shown.")
    return chosen(input("Which one? Type its number, or owner/name: ").strip(), choices[:SHOWN])


def chosen(answer: str, choices: list[ProjectChoice]) -> str:
    if not answer.isdecimal():
        return answer
    if not 1 <= int(answer) <= len(choices):
        raise SourceError(f"there is no number {answer} in the list.")
    return choices[int(answer) - 1].target
