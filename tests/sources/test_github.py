"""The GitHub source, with a stand-in for GitHub."""
from __future__ import annotations

import io
import tarfile
from datetime import datetime

import httpx
import pytest

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import GithubAccount, ProjectChoice
from paraxyte.sources import github
from paraxyte.sources.github import Github, parse

TOKEN = {"token": "github_pat_example"}


def archive(**files: str) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(f"owner-shop-abc123/{name}")
            info.size = len(text)
            tar.addfile(info, io.BytesIO(text.encode()))
    return buffer.getvalue()


@pytest.mark.parametrize(
    "text", ["owner/my.shop", "https://github.com/owner/my.shop", "https://github.com/owner/my.shop.git/"]
)
def test_parse(text: str):
    assert parse(text) == "owner/my.shop"


@pytest.mark.parametrize("text", ["", "shop", "a/b/c", "owner/..", "../user", "https://evil.example/a/b"])
def test_parse_refuses(text: str):
    with pytest.raises(SourceError, match="owner/name"):
        parse(text)


def test_fetch_downloads_the_project_and_cleans_up(answers):
    answers(lambda request: httpx.Response(200, content=archive(**{"app.py": "x = 1"})))
    with Github().fetch("owner/shop") as project:
        assert (project.name, project.from_git) == ("owner/shop", True)
        assert (project.root / "app.py").read_text() == "x = 1"
    assert not project.root.exists()


def test_the_token_stays_with_github(answers):
    seen: dict[str, str | None] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen[request.url.host] = request.headers.get("Authorization")
        if request.url.host == "api.github.com":
            return httpx.Response(302, headers={"Location": "https://elsewhere.example/file"})
        return httpx.Response(200, content=archive())

    answers(handler)
    with Github(TOKEN).fetch("owner/shop"):
        pass
    assert seen == {"api.github.com": "Bearer github_pat_example", "elsewhere.example": None}


def test_choices(answers):
    row = {"full_name": "owner/shop", "language": "Python", "private": True}
    answers(lambda request: httpx.Response(200, json=[row]))
    assert Github(TOKEN).choices() == [ProjectChoice("owner/shop", "Python, private")]


def test_a_browser_sign_in_lists_only_the_chosen_repositories(answers):
    def row(name: str, pushed: str | None) -> dict:
        return {"full_name": name, "language": None, "private": True, "pushed_at": pushed}

    lists = {
        "/user/installations": {"total_count": 2, "installations": [{"id": 1}, {"id": 2}]},
        "/user/installations/1/repositories": {
            "total_count": 2, "repositories": [row("me/new", None), row("me/old", "2025-01-01T00:00:00Z")],
        },
        "/user/installations/2/repositories": {
            "total_count": 1, "repositories": [row("team/shop", "2026-01-01T00:00:00Z")],
        },
    }
    answers(lambda request: httpx.Response(200, json=lists[request.url.path]))
    found = [choice.target for choice in Github({"token": "ghu_example"}).choices()]
    assert found == ["team/shop", "me/old", "me/new"]


def test_long_lists_are_read_page_by_page(answers):
    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        return httpx.Response(200, json={"total_count": 150, "rows": [{}] * (100 if page == 1 else 50)})

    answers(handler)
    with httpx.Client(base_url=github.API) as client:
        assert len(github.pages(client, "/list", "rows")) == 150


@pytest.mark.parametrize(
    ("headers", "expires"),
    [({"github-authentication-token-expiration": "2027-03-28 09:00:00 UTC"}, datetime(2027, 3, 28)), ({}, None)],
)
def test_account(answers, headers: dict[str, str], expires: datetime | None):
    answers(lambda request: httpx.Response(200, json={"login": "me"}, headers=headers))
    assert Github(TOKEN).account() == GithubAccount("me", expires)


def test_choices_needs_a_token():
    with pytest.raises(SourceError, match="paraxyte setup github"):
        Github().choices()


@pytest.mark.parametrize(
    ("code", "words"), [(401, "expired"), (403, "refused"), (404, "private"), (500, "error 500")]
)
def test_errors_say_what_to_do_and_never_show_the_token(answers, code: int, words: str):
    answers(lambda request: httpx.Response(code))
    with pytest.raises(SourceError, match=words) as error:
        Github(TOKEN).choices()
    assert "github_pat" not in str(error.value)


def test_no_connection(answers):
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    answers(fail)
    with pytest.raises(SourceError, match="could not be reached"), Github().fetch("owner/shop"):
        pass


def test_a_download_that_is_too_big_stops(answers, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(github, "MAX_DOWNLOAD", 10)
    answers(lambda request: httpx.Response(200, content=archive(**{"a": "b"})))
    with pytest.raises(SourceError, match="too big"), Github().fetch("owner/shop"):
        pass
