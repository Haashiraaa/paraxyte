"""The GitHub source, with a stand-in for GitHub."""
from __future__ import annotations

import io
import tarfile
from collections.abc import Callable

import httpx
import pytest

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import ProjectChoice
from paraxyte.sources import github
from paraxyte.sources.github import Github, parse

Handler = Callable[[httpx.Request], httpx.Response]
TOKEN = {"token": "github_pat_example"}


def archive(**files: str) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, text in files.items():
            info = tarfile.TarInfo(f"owner-shop-abc123/{name}")
            info.size = len(text)
            tar.addfile(info, io.BytesIO(text.encode()))
    return buffer.getvalue()


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], None]:
    """Sends every request to the given function in place of GitHub."""
    real = httpx.Client

    def use(handler: Handler) -> None:
        transport = httpx.MockTransport(handler)
        monkeypatch.setattr(github.httpx, "Client", lambda **kw: real(transport=transport, **kw))

    return use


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
