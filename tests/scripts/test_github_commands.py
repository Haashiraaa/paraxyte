from __future__ import annotations

import stat
import sys
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from paraxyte.accounts import github as account
from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SettingsError, SignInFailed, SourceError
from paraxyte.schemas import DeviceCode, GithubAccount, GithubSignIn, Project, ProjectChoice
from paraxyte.scripts import _pick, check
from paraxyte.scripts.setup import github as sign_in
from paraxyte.sources.github import Github

CHOICES = [ProjectChoice("me/shop", "Python, private"), ProjectChoice("me/blog", "Python, public")]


@pytest.fixture(autouse=True)
def fake_github(monkeypatch: pytest.MonkeyPatch, practice: Project) -> list[str]:
    fetched: list[str] = []
    monkeypatch.setattr(Github, "choices", lambda self: CHOICES)
    monkeypatch.setattr(Github, "fetch", lambda self, name: fetched.append(name) or nullcontext(practice))
    monkeypatch.setattr(Github, "account", lambda self: GithubAccount("me", datetime(2027, 3, 28)))
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: "")
    monkeypatch.setattr("webbrowser.open", lambda _: True)
    monkeypatch.setenv("PARAXYTE_SCANNERS", '[{"name": "ruff"}]')
    return fetched


def answers_with(monkeypatch: pytest.MonkeyPatch, *answers: str) -> list[str]:
    """Answers the questions in this order, and returns the ones that were asked."""
    left, asked = list(answers), []

    def answer(question: str, *_, **__) -> str:
        asked.append(question)
        return left.pop(0)

    for module, name in ((_pick, "choose"), (_pick, "ask_text"), (sign_in, "choose"), (sign_in, "ask_hidden")):
        monkeypatch.setattr(module, name, answer)
    return asked


def in_the_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    done = {"access": "ghu_x", "renewal": "ghr_x", "expires": datetime.now(UTC) + timedelta(hours=8)}
    monkeypatch.setattr(account, "ask_code", lambda: DeviceCode("WDJB-MJHT", "hidden-code", 5, 900))
    monkeypatch.setattr(account, "wait_for_approval", lambda _: GithubSignIn.model_validate(done))


def test_pick_a_project_and_a_budget(monkeypatch, fake_github: list[str]):
    asked = answers_with(monkeypatch, "me/blog", "some")
    assert check.main(["--github", "--no-open"]) == 0
    assert (fake_github, len(asked)) == (["me/blog"], 2)


def test_type_a_project_that_is_not_in_the_list(monkeypatch, fake_github: list[str]):
    asked = answers_with(monkeypatch, _pick.OTHER, "other/app")
    assert check.main(["--github", "--no-open", "--budget", "free"]) == 0
    assert (fake_github, len(asked)) == (["other/app"], 2)


def test_a_name_skips_the_questions(monkeypatch, fake_github: list[str]):
    asked = answers_with(monkeypatch)
    assert check.main(["--github", "me/shop", "--no-open"]) == 0
    assert (fake_github, asked) == (["me/shop"], [])


def test_a_script_must_name_the_project(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    with pytest.raises(SettingsError, match="owner/name"):
        _pick.pick(Github())


def test_a_token_is_saved_and_other_secrets_stay(monkeypatch, capsys, own_home: Path):
    own_home.mkdir()
    env = own_home / ".env"
    env.write_text("PARAXYTE_BUDGET=some\n")
    answers_with(monkeypatch, "token", "first-token", "token", "second-token")
    assert sign_in.main([]) == 0
    assert sign_in.main([]) == 0        # already connected, so it asks nothing
    assert "first-token" in env.read_text()
    sign_in.main(["--rotate"])
    assert env.read_text() == "PARAXYTE_BUDGET=some\nPARAXYTE_GITHUB_TOKEN=second-token\n"
    shown = capsys.readouterr().out + repr(get_settings())
    assert "first-token" not in shown and "second-token" not in shown
    assert "28 March 2027" in shown
    if sys.platform != "win32":
        assert stat.S_IMODE(env.stat().st_mode) == 0o600


def test_a_token_github_refuses_is_not_saved(monkeypatch, own_home: Path):
    def refuse(self: Github) -> GithubAccount:
        raise SourceError("not accepted")

    monkeypatch.setattr(Github, "account", refuse)
    answers_with(monkeypatch, "token", "bad-token")
    with pytest.raises(SourceError):
        sign_in.main([])
    assert not (own_home / ".env").exists()


def test_the_browser_way_takes_the_place_of_the_token(monkeypatch, capsys, own_home: Path):
    in_the_browser(monkeypatch)
    answers_with(monkeypatch, "token", "first-token", "browser")
    sign_in.main([])
    assert sign_in.main(["--rotate"]) == 0
    env, shown = (own_home / ".env").read_text(), capsys.readouterr().out
    assert "ghu_x" in env and "first-token" not in env
    assert "WDJB-MJHT" in shown and "Connected as me" in shown and "me/shop" in shown
    assert not any(secret in shown for secret in ("ghu_x", "ghr_x", "hidden-code"))


def test_a_browser_sign_in_that_fails_keeps_the_token(monkeypatch, own_home: Path):
    def refuse(code: DeviceCode) -> GithubSignIn:
        raise SignInFailed("cancelled")

    in_the_browser(monkeypatch)
    monkeypatch.setattr(account, "wait_for_approval", refuse)
    answers_with(monkeypatch, "token", "first-token", "browser")
    sign_in.main([])
    with pytest.raises(SignInFailed):
        sign_in.main(["--rotate"])
    assert "first-token" in (own_home / ".env").read_text()


def test_someone_new_is_sent_to_choose_repositories(monkeypatch):
    lists, opened = [[], CHOICES], []
    in_the_browser(monkeypatch)
    monkeypatch.setattr(Github, "choices", lambda self: lists.pop(0))
    monkeypatch.setattr("webbrowser.open", lambda url: opened.append(url) or True)
    answers_with(monkeypatch, "browser")
    assert sign_in.main([]) == 0
    assert opened == [account.CODE_PAGE, account.REPOSITORIES_PAGE]


def test_disconnect(monkeypatch, own_home: Path):
    in_the_browser(monkeypatch)
    answers_with(monkeypatch, "browser")
    sign_in.main([])
    assert sign_in.main(["--disconnect"]) == 0
    assert "ghu_x" not in (own_home / ".env").read_text()
    monkeypatch.setenv("PARAXYTE_GITHUB_TOKEN", "from-the-terminal")
    with pytest.raises(SettingsError, match="outside Paraxyte"):
        sign_in.main(["--disconnect"])


def test_repositories_is_only_for_the_browser_way(monkeypatch):
    with pytest.raises(SettingsError, match="browser sign-in"):
        sign_in.main(["--repositories"])
    in_the_browser(monkeypatch)
    answers_with(monkeypatch, "browser")
    sign_in.main([])
    assert sign_in.main(["--repositories"]) == 0
