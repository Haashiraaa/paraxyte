from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from paraxyte.config.settings import Settings, get_settings
from paraxyte.exceptions.errors import DownloadFailed, ServerError, SettingsError
from paraxyte.schemas import PluginChoice
from paraxyte.scripts import check
from paraxyte.scripts.setup import browser, server
from paraxyte.servers.yours import is_yours
from tests.servers.practice import serve


def test_check_a_running_site(capsys: pytest.CaptureFixture[str]):
    with serve({"/": (200, [], "Shop"), "/.env": (200, [], "PASSWORD=hunter2")}) as (address, _):
        assert check.main(["--server", address, "--no-open"]) == 0
    said = capsys.readouterr().out
    assert "Not ready to go live" in said and f"{address}/.env" in said
    assert "Not checked: encryption" in said
    assert "hunter2" not in said


def test_the_site_must_be_named():
    with pytest.raises(ServerError, match="which site"):
        check.main(["--server"])


@pytest.fixture
def answer(monkeypatch: pytest.MonkeyPatch) -> Callable[[bool], list[str]]:
    """A person at the terminal who always gives the same answer."""
    def use(yes: bool) -> list[str]:
        asked: list[str] = []
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        monkeypatch.setattr(server, "ask_yes", lambda question: asked.append(question) or yes)
        return asked

    return use


def test_a_yes_is_asked_once(answer: Callable[[bool], list[str]]):
    asked = answer(True)
    check.ask_if_yours("shop.test", get_settings())
    check.ask_if_yours("www.shop.test", get_settings())
    assert asked == ["Is shop.test yours, or do you have permission to check it?"]
    server.main(["shop.test", "--forget"])
    assert not is_yours("https://shop.test")


def test_a_no_is_not_kept(answer: Callable[[bool], list[str]]):
    asked = answer(False)
    check.ask_if_yours("shop.test", get_settings())
    check.ask_if_yours("shop.test", get_settings())
    assert len(asked) == 2 and not is_yours("https://shop.test")


def test_nobody_is_asked_without_need(answer: Callable[[bool], list[str]], monkeypatch: pytest.MonkeyPatch):
    asked = answer(True)
    check.ask_if_yours("localhost:8000", get_settings())
    check.ask_if_yours("shop.test", Settings(probes=[PluginChoice(name="headers")]))
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    check.ask_if_yours("shop.test", get_settings())
    assert asked == [] and not is_yours("https://shop.test")
    with pytest.raises(SettingsError, match=r"sites\.txt"):
        server.main(["shop.test"])


def test_the_key_of_older_versions_does_no_harm(own_home: Path):
    own_home.mkdir()
    (own_home / ".env").write_text("PARAXYTE_SERVER_KEY=abc\n")
    assert get_settings().budget == "free"


def test_setup_browser_says_what_is_missing(monkeypatch):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    with pytest.raises(DownloadFailed, match=r"paraxyte\[design\]"):
        browser.main([])
