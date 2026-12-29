"""Signing in through the browser, with a stand-in for GitHub."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest

from paraxyte.accounts import github as account
from paraxyte.config.env_file import save_secret
from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SignInFailed
from paraxyte.schemas import DeviceCode, GithubSignIn

NOW = datetime(2026, 12, 28, 12, tzinfo=UTC)
CODE = DeviceCode("WDJB-MJHT", "device-secret", interval=5, lasts=60)
APPROVED = {"access_token": "ghu_new", "refresh_token": "ghr_new", "expires_in": 28800}


def signed_in(expires: datetime) -> GithubSignIn:
    return GithubSignIn.model_validate({"access": "ghu_old", "renewal": "ghr_old", "expires": expires})


@pytest.fixture
def github(answers) -> list[dict[str, str]]:
    """What was sent to GitHub. It answers with the dicts in `github.answers`, one after the other."""
    sent: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append({key: values[0] for key, values in parse_qs(request.content.decode()).items()})
        return httpx.Response(200, json=ANSWERS.pop(0))

    answers(handler)
    return sent


ANSWERS: list[dict] = []


def will_answer(*dicts: dict) -> None:
    ANSWERS[:] = dicts


def test_ask_code_sends_no_secret(github):
    will_answer({"user_code": "WDJB-MJHT", "device_code": "device-secret", "interval": 5, "expires_in": 60})
    assert account.ask_code() == CODE
    assert github == [{"client_id": account.CLIENT_ID}]
    assert "device-secret" not in repr(CODE)


def test_waits_until_approved_and_slows_down_when_told(github):
    will_answer({"error": "authorization_pending"}, {"error": "slow_down"}, APPROVED)
    pauses: list[float] = []
    sign_in = account.wait_for_approval(CODE, pauses.append)
    assert sign_in.access.get_secret_value() == "ghu_new"
    assert pauses == [5, 5, 10]
    assert "ghu_new" not in repr(sign_in) and "ghr_new" not in repr(sign_in)


@pytest.mark.parametrize(("problem", "words"), [("access_denied", "Cancel"), ("something_new", "something_new")])
def test_a_refusal_stops_the_wait(github, problem: str, words: str):
    will_answer({"error": problem})
    with pytest.raises(SignInFailed, match=words):
        account.wait_for_approval(CODE, lambda _: None)


def test_stops_when_the_code_is_too_old(github):
    will_answer(*[{"error": "authorization_pending"}] * 12)
    with pytest.raises(SignInFailed, match="too old"):
        account.wait_for_approval(CODE, lambda _: None)
    assert ANSWERS == []


def test_a_good_sign_in_is_used_as_it_is(github):
    account.save(signed_in(NOW + timedelta(hours=1)))
    token = account.current_token(NOW)
    assert token and token.get_secret_value() == "ghu_old"
    assert github == []


def test_an_ending_sign_in_is_renewed_and_saved(github, own_home: Path):
    account.save(signed_in(NOW + timedelta(minutes=5)))
    will_answer(APPROVED)
    token = account.current_token(NOW)
    assert token and token.get_secret_value() == "ghu_new"
    assert github[0]["refresh_token"] == "ghr_old"
    env = (own_home / ".env").read_text()
    assert "ghr_new" in env and "ghr_old" not in env


def test_a_sign_in_that_another_paraxyte_renewed_first(github, monkeypatch):
    old = signed_in(NOW)
    save_secret(account.SECRET, json.dumps({"access": "ghu_2", "renewal": "ghr_2", "expires": NOW.isoformat()}))
    will_answer({"error": "bad_refresh_token"})
    assert account.renew(old).access.get_secret_value() == "ghu_2"


def test_a_sign_in_that_has_ended_says_what_to_do(github):
    account.save(signed_in(NOW))
    will_answer({"error": "bad_refresh_token"})
    with pytest.raises(SignInFailed, match="setup github --rotate"):
        account.current_token(NOW)


def test_a_pasted_token_comes_first_and_nothing_is_fine(github):
    assert account.current_token(NOW) is None
    account.save(signed_in(NOW))
    save_secret("PARAXYTE_GITHUB_TOKEN", "pasted")
    token = account.current_token(NOW)
    assert token and token.get_secret_value() == "pasted"
    assert get_settings().github_sign_in
