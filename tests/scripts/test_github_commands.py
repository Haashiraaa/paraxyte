from __future__ import annotations

import stat
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest

from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import Project, ProjectChoice
from paraxyte.scripts import _pick, check
from paraxyte.scripts.setup import github as sign_in
from paraxyte.sources.github import Github

CHOICES = [ProjectChoice("me/shop", "Python, private"), ProjectChoice("me/blog", "Python, public")]


@pytest.fixture(autouse=True)
def fake_github(monkeypatch: pytest.MonkeyPatch, practice: Project) -> list[str]:
    fetched: list[str] = []
    monkeypatch.setattr(Github, "choices", lambda self: CHOICES)
    monkeypatch.setattr(Github, "fetch", lambda self, name: fetched.append(name) or nullcontext(practice))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setenv("PARAXYTE_SCANNERS", '[{"name": "ruff"}]')
    return fetched


@pytest.mark.parametrize(("typed", "expected"), [("2", "me/blog"), ("other/app", "other/app")])
def test_pick_from_the_list(monkeypatch, fake_github: list[str], typed: str, expected: str):
    monkeypatch.setattr("builtins.input", lambda _: typed)
    assert check.main(["--github", "--no-open"]) == 0
    assert fake_github == [expected]


def test_a_name_skips_the_list(fake_github: list[str]):
    assert check.main(["--github", "me/shop", "--no-open"]) == 0
    assert fake_github == ["me/shop"]


@pytest.mark.parametrize("number", ["0", "3"])
def test_a_number_that_is_not_in_the_list(number: str):
    with pytest.raises(SourceError, match="no number"):
        _pick.chosen(number, CHOICES)


def test_a_script_must_name_the_project(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    with pytest.raises(SourceError, match="owner/name"):
        _pick.pick(Github())


def test_sign_in_saves_the_token_and_keeps_other_secrets(monkeypatch, capsys, own_home: Path):
    own_home.mkdir()
    env = own_home / ".env"
    env.write_text("PARAXYTE_BUDGET=some\n")
    monkeypatch.setattr(sign_in, "getpass", lambda _: "first-token")
    assert sign_in.main([]) == 0
    monkeypatch.setattr(sign_in, "getpass", lambda _: "second-token")
    sign_in.main([])
    assert "first-token" in env.read_text()
    sign_in.main(["--rotate"])
    assert env.read_text() == "PARAXYTE_BUDGET=some\nPARAXYTE_GITHUB_TOKEN=second-token\n"
    shown = capsys.readouterr().out + repr(get_settings())
    assert "first-token" not in shown and "second-token" not in shown
    if sys.platform != "win32":
        assert stat.S_IMODE(env.stat().st_mode) == 0o600


def test_a_token_github_refuses_is_not_saved(monkeypatch, own_home: Path):
    def refuse(self: Github) -> list[ProjectChoice]:
        raise SourceError("not accepted")

    monkeypatch.setattr(Github, "choices", refuse)
    monkeypatch.setattr(sign_in, "getpass", lambda _: "bad-token")
    with pytest.raises(SourceError):
        sign_in.main([])
    assert not (own_home / ".env").exists()
