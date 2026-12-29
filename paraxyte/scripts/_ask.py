"""Questions in the terminal: menus for the arrow keys, and text that stays hidden."""
from __future__ import annotations

import sys
from collections.abc import Sequence

import questionary

from paraxyte.exceptions.errors import SettingsError
from paraxyte.schemas import Option

STYLE = questionary.Style([
    ("qmark", "fg:#0b8f82 bold"),
    ("question", "bold"),
    ("instruction", "fg:#7d7399"),
    ("pointer", "fg:#0b8f82 bold"),
    ("highlighted", "fg:#0b8f82 bold"),
    ("answer", "fg:#8a63f0"),
])


def choose(question: str, options: Sequence[Option], start: str | None = None, search: bool = False) -> str:
    """The value of the option the person picks. With `search`, typing makes the list shorter."""
    choices = [questionary.Choice(option.label + option.about, option.value) for option in options]
    answer = questionary.select(
        question, choices, default=start, style=STYLE, use_search_filter=search, use_jk_keys=not search,
        instruction="(use the arrow keys, or type to search)" if search else "(use the arrow keys)",
        erase_when_done=True,       # the whole list goes, and one line with the answer stays
    ).unsafe_ask()
    picked = next(option for option in options if option.value == answer)
    questionary.print("? ", style="fg:#0b8f82 bold", end="")
    questionary.print(f"{question}  ", style="bold", end="")
    questionary.print(picked.label.strip(), style="fg:#8a63f0")
    return answer


def ask_text(question: str) -> str:
    return questionary.text(question, style=STYLE).unsafe_ask().strip()


def ask_hidden(question: str) -> str:
    return questionary.password(question, style=STYLE).unsafe_ask().strip()


def ask_yes(question: str) -> bool:
    """Only a yes counts as one: Enter alone means no."""
    return questionary.confirm(question, default=False, style=STYLE).unsafe_ask()


def need_person(instead: str) -> None:
    """Stops when nobody can answer, such as in CI."""
    if not is_person():
        raise SettingsError(instead)


def is_person() -> bool:
    return sys.stdin.isatty()
