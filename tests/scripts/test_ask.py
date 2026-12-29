"""The menus, with real key presses and no real terminal."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import PipeInput, create_pipe_input
from prompt_toolkit.output import DummyOutput

from paraxyte.schemas import Budget, ProjectChoice
from paraxyte.scripts import _pick
from paraxyte.scripts._ask import ask_hidden, ask_yes, choose

DOWN, ENTER, CTRL_C = "\x1b[B", "\r", "\x03"
PROJECTS = _pick.to_options([ProjectChoice("me/shop", "Python"), ProjectChoice("me/blog", "Python")])


@pytest.fixture
def keys(monkeypatch) -> Iterator[PipeInput]:
    monkeypatch.setattr("paraxyte.scripts._ask.questionary.print", lambda *_, **__: None)
    with create_pipe_input() as pipe, create_app_session(input=pipe, output=DummyOutput()):
        yield pipe


@pytest.mark.parametrize(
    ("typed", "picked"),
    [(ENTER, "me/shop"), (DOWN + ENTER, "me/blog"), ("blog" + ENTER, "me/blog"), (DOWN * 2 + ENTER, _pick.OTHER)],
)
def test_pick_a_project(keys: PipeInput, typed: str, picked: str):
    keys.send_text(typed)
    assert choose("Which?", PROJECTS, search=True) == picked


def test_the_budget_from_the_settings_is_marked_first(keys: PipeInput):
    keys.send_text(ENTER)
    assert _pick.pick_budget(Budget.SOME) is Budget.SOME


def test_hidden_text_and_stopping(keys: PipeInput):
    keys.send_text(" a-token " + ENTER)
    assert ask_hidden("Token:") == "a-token"
    keys.send_text(CTRL_C)
    with pytest.raises(KeyboardInterrupt):
        choose("Which?", PROJECTS)


@pytest.mark.parametrize(("typed", "yes"), [("y", True), ("n", False), (ENTER, False)])
def test_only_a_yes_is_a_yes(keys: PipeInput, typed: str, yes: bool):
    keys.send_text(typed)
    assert ask_yes("Is it yours?") is yes
