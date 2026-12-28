"""Signs in to GitHub through the browser, with GitHub's "device flow".

GitHub gives a short code, the person types it on github.com, and Paraxyte gets a sign-in that can only read the
repositories they chose. It works for eight hours at a time, and is renewed for as long as it is used at least
once every six months. No password and no app secret is involved."""
from __future__ import annotations

import json
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from pydantic import SecretStr

from paraxyte.config.env_file import remove_secret, save_secret
from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SignInFailed
from paraxyte.schemas import DeviceCode, GithubSignIn
from paraxyte.sources.github import friendly_errors

CLIENT_ID = "Iv23liLIiePidtO0Lap1"       # names the app and is public: it gives no access to anything
CODE_PAGE = "https://github.com/login/device"
REPOSITORIES_PAGE = "https://github.com/apps/paraxyte/installations/new"

SECRET = "PARAXYTE_GITHUB_SIGN_IN"
EARLY = timedelta(minutes=10)           # renewed this long before it ends, so it outlasts a check
AGAIN = "Run `paraxyte setup github --rotate` to connect again."
REFUSED = {
    "access_denied": "you chose Cancel on GitHub, so nothing was connected.",
    "expired_token": "the code is too old. Run `paraxyte setup github` for a new one.",
    "bad_refresh_token": f"the GitHub sign-in has ended. {AGAIN}",
}


def ask_code() -> DeviceCode:
    answer = post("/login/device/code", {})
    return DeviceCode(answer["user_code"], answer["device_code"], answer["interval"], answer["expires_in"])


def wait_for_approval(code: DeviceCode, sleep: Callable[[float], None] = time.sleep) -> GithubSignIn:
    """Asks GitHub every few seconds whether the person has approved."""
    data = {"device_code": code.secret, "grant_type": "urn:ietf:params:oauth:grant-type:device_code"}
    pause, waited = code.interval, 0
    while waited < code.lasts:
        sleep(pause)
        waited += pause
        answer = post("/login/oauth/access_token", data)
        problem = answer.get("error")
        if problem == "slow_down":
            pause += 5
        elif problem != "authorization_pending":
            return to_sign_in(answer)
    raise SignInFailed(REFUSED["expired_token"])


def current_token(now: datetime | None = None) -> SecretStr | None:
    """The token to use now: a pasted one, or the browser sign-in, renewed when it is about to end."""
    get_settings.cache_clear()          # the Claude connector runs for days, and the file may have changed
    settings, now = get_settings(), now or datetime.now(UTC)
    if settings.github_token or not settings.github_sign_in:
        return settings.github_token
    if now < settings.github_sign_in.expires - EARLY:
        return settings.github_sign_in.access
    return renew(settings.github_sign_in).access


def renew(old: GithubSignIn) -> GithubSignIn:
    """Trades the sign-in for a new one. GitHub allows that once, and the old one stops working."""
    data = {"refresh_token": old.renewal.get_secret_value(), "grant_type": "refresh_token"}
    try:
        new = to_sign_in(post("/login/oauth/access_token", data))
    except SignInFailed:
        get_settings.cache_clear()      # another Paraxyte may have renewed it a moment ago
        saved = get_settings().github_sign_in
        if saved and saved != old:
            return saved
        raise
    save(new)
    return new


def save(sign_in: GithubSignIn) -> None:
    shown = {
        "access": sign_in.access.get_secret_value(),
        "renewal": sign_in.renewal.get_secret_value(),
        "expires": sign_in.expires.isoformat(),
    }
    save_secret(SECRET, json.dumps(shown))


def forget() -> None:
    remove_secret(SECRET)


def to_sign_in(answer: dict[str, Any]) -> GithubSignIn:
    if problem := answer.get("error"):
        raise SignInFailed(REFUSED.get(problem, f"GitHub did not allow it ({problem}). {AGAIN}"))
    expires = datetime.now(UTC) + timedelta(seconds=answer["expires_in"])
    return GithubSignIn(access=answer["access_token"], renewal=answer["refresh_token"], expires=expires)


def post(path: str, data: dict[str, str]) -> dict[str, Any]:
    with friendly_errors(), httpx.Client(base_url="https://github.com", timeout=30) as client:
        answer = client.post(path, data={"client_id": CLIENT_ID, **data}, headers={"Accept": "application/json"})
    if not answer.is_success:
        raise SignInFailed(f"GitHub answered with error {answer.status_code}. Try again later.")
    return answer.json()
