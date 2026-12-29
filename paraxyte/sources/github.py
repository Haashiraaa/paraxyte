"""A repository on GitHub: any public one, and private ones with a token. Only ever reads."""
from __future__ import annotations

import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import IO, Any

import httpx
from pydantic import BaseModel, SecretStr

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import GithubAccount, Project, ProjectChoice
from paraxyte.sources.base import Source
from paraxyte.sources.unpack import unpack

API = "https://api.github.com"
MAX_DOWNLOAD = 200 * 1024 * 1024
REPOSITORY = re.compile(r"(?:https://github\.com/)?([\w-]+/(?!\.+(?:/|$))[\w.-]+?)(?:\.git)?/?", re.ASCII)

APP_TOKEN = "ghu_"      # how GitHub starts the tokens of a browser sign-in
MAX_PAGES = 10          # of 100 repositories each

SIGN_IN = "Run `paraxyte setup github` to connect."
PROBLEMS = {
    401: "GitHub did not accept the token. It may have expired. Run `paraxyte setup github --rotate` to connect again.",
    403: f"GitHub refused. The token may not allow this, or there were too many requests. {SIGN_IN}",
    404: f"GitHub has no such repository, or it is private and Paraxyte may not read it. {SIGN_IN}",
    429: "GitHub got too many requests. Wait a few minutes and try again.",
}


class GithubSettings(BaseModel):
    token: SecretStr | None = None


class Github(Source):
    name = "github"
    settings_model = GithubSettings
    settings: GithubSettings

    @contextmanager
    def fetch(self, target: str) -> Iterator[Project]:
        repository = parse(target)
        with tempfile.TemporaryDirectory(prefix="paraxyte-") as folder, tempfile.TemporaryFile() as file:
            self._download(f"/repos/{repository}/tarball", file)
            root = Path(folder).resolve()
            unpack(file, root)
            yield Project(name=repository, root=root, from_git=True)

    def choices(self) -> list[ProjectChoice]:
        if not self.settings.token:
            raise SourceError(f"to list your repositories, GitHub has to know who you are. {SIGN_IN}")
        with self._client() as client, friendly_errors():
            if self.settings.token.get_secret_value().startswith(APP_TOKEN):
                return [to_choice(row) for row in chosen_repositories(client)]
            answer = client.get("/user/repos", params={"sort": "pushed", "per_page": 100})
            check_answer(answer)
            return [to_choice(row) for row in answer.json()]

    def account(self) -> GithubAccount:
        """Whose token it is."""
        with self._client() as client, friendly_errors():
            answer = client.get("/user")
            check_answer(answer)
            return GithubAccount(answer.json()["login"], end_of(answer))

    def _client(self) -> httpx.Client:
        token = self.settings.token
        headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
        # httpx drops the token when GitHub sends the download on to another host
        return httpx.Client(base_url=API, headers=headers, timeout=30, follow_redirects=True)

    def _download(self, path: str, file: IO[bytes]) -> None:
        with friendly_errors(), self._client() as client, client.stream("GET", path) as answer:
            check_answer(answer)
            for chunk in answer.iter_bytes():
                file.write(chunk)
                if file.tell() > MAX_DOWNLOAD:
                    raise SourceError("the repository is too big to download (over 200 MB).")
        file.seek(0)


def parse(target: str) -> str:
    found = REPOSITORY.fullmatch(target.strip())
    if not found:
        raise SourceError(f"{target!r} is not a repository. Write it as owner/name.")
    return found[1]


def chosen_repositories(client: httpx.Client) -> list[dict[str, Any]]:
    """The ones the person let Paraxyte read when signing in, in their own account and in organizations."""
    places = pages(client, "/user/installations", "installations")
    rows = [row for place in places
            for row in pages(client, f"/user/installations/{place['id']}/repositories", "repositories")]
    return sorted(rows, key=lambda row: row["pushed_at"] or "", reverse=True)


def pages(client: httpx.Client, path: str, key: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for page in range(1, MAX_PAGES + 1):
        answer = client.get(path, params={"per_page": 100, "page": page})
        check_answer(answer)
        rows += answer.json()[key]
        if len(rows) >= answer.json()["total_count"]:
            break
    return rows


def end_of(answer: httpx.Response) -> datetime | None:
    """GitHub says when a token ends as `2027-03-28 09:00:00 UTC`."""
    try:
        return datetime.fromisoformat(answer.headers["github-authentication-token-expiration"][:10])
    except (KeyError, ValueError):
        return None


def to_choice(row: dict[str, Any]) -> ProjectChoice:
    about = [row["language"] or "no code", "private" if row["private"] else "public"]
    return ProjectChoice(target=row["full_name"], about=", ".join(about))


def check_answer(answer: httpx.Response) -> None:
    if not answer.is_success:
        code = answer.status_code
        raise SourceError(PROBLEMS.get(code, f"GitHub answered with error {code}. Try again later."))


@contextmanager
def friendly_errors() -> Iterator[None]:
    try:
        yield
    except httpx.HTTPError as exc:
        raise SourceError(f"GitHub could not be reached ({type(exc).__name__}).") from exc
