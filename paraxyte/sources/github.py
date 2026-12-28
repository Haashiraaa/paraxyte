"""A repository on GitHub: any public one, and private ones with a token. Only ever reads."""
from __future__ import annotations

import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any

import httpx
from pydantic import BaseModel, SecretStr

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import Project, ProjectChoice
from paraxyte.sources.base import Source
from paraxyte.sources.unpack import unpack

API = "https://api.github.com"
MAX_DOWNLOAD = 200 * 1024 * 1024
REPOSITORY = re.compile(r"(?:https://github\.com/)?([\w-]+/(?!\.+(?:/|$))[\w.-]+?)(?:\.git)?/?", re.ASCII)

SIGN_IN = "Run `paraxyte setup github` to sign in."
PROBLEMS = {
    401: f"GitHub did not accept the token. It may have expired. {SIGN_IN}",
    403: f"GitHub refused. The token may not allow this, or there were too many requests. {SIGN_IN}",
    404: f"GitHub has no such repository, or it is private and the token cannot see it. {SIGN_IN}",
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
            answer = client.get("/user/repos", params={"sort": "pushed", "per_page": 100})
            check_answer(answer)
            return [to_choice(row) for row in answer.json()]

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
