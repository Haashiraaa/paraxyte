from __future__ import annotations

import pytest

from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import DownloadFailed, ServerError
from paraxyte.scripts import check
from paraxyte.scripts.setup import browser, server
from paraxyte.servers.proof import code_for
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


def test_the_code_stays_the_same_until_it_is_rotated(capsys: pytest.CaptureFixture[str]):
    def code() -> str:
        key = get_settings().server_key
        return code_for("https://shop.com", key.get_secret_value() if key else "")

    server.main(["shop.com"])
    first = code()
    assert first in capsys.readouterr().out
    server.main(["shop.com"])
    assert code() == first
    server.main(["shop.com", "--rotate"])
    assert code() != first


def test_setup_browser_says_what_is_missing(monkeypatch):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    with pytest.raises(DownloadFailed, match=r"paraxyte\[design\]"):
        browser.main([])
