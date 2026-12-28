"""Lets the person pick one of a source's projects, and a budget."""
from __future__ import annotations

from paraxyte.schemas import Budget, Option, ProjectChoice
from paraxyte.scripts._ask import ask_text, choose, need_person
from paraxyte.sources.base import Source

OTHER = ""
BUDGETS = [
    Option(Budget.FREE, "Nothing     ", "free fixes only"),
    Option(Budget.SOME, "Some money  ", "also shows small paid options"),
    Option(Budget.FLEXIBLE, "Flexible    ", "shows every option"),
]


def pick(source: Source) -> str:
    """The project chosen from the list, or typed in full."""
    need_person("say which project to check, as owner/name.")
    options = to_options(source.choices())
    return choose("Which project do you want to check?", options, search=True) or ask_text("Its owner/name:")


def pick_budget(start: Budget) -> Budget:
    return Budget(choose("What can you spend on fixes?", BUDGETS, start=start))


def to_options(choices: list[ProjectChoice]) -> list[Option]:
    width = max([len(choice.target) for choice in choices] + [len("Another one")]) + 2
    found = [Option(choice.target, choice.target.ljust(width), choice.about) for choice in choices]
    return [*found, Option(OTHER, "Another one".ljust(width), "type its owner/name")]
