"""Secrets: is there a password or key in what every visitor's browser gets?

Reads the home page and the site's own scripts, which a browser loads anyway. A secret that is found is never shown,
saved or sent anywhere."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Iterator
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin

import httpx

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.probes.base import Probe
from paraxyte.schemas import Finding, Page, SecretForm, Server
from paraxyte.servers.visit import get, origin

FORMS = Path(__file__).parent / "secrets.toml"
MOST_SCRIPTS = 20
MOST_BYTES = 3_000_000      # of one script: they are often packed into one big file
VARIED = 6                  # different characters. Fewer is an example, such as xxxxxxxx
EXAMPLES = re.compile(r"passw(or)?d|example|placeholder|changeme|your[_-]", re.IGNORECASE)


@lru_cache
def load_forms() -> tuple[SecretForm, ...]:
    rows = tomllib.loads(FORMS.read_text(encoding="utf-8"))["secret"]
    return tuple(SecretForm.model_validate(row) for row in rows)


class Secrets(Probe):
    name = "secrets"
    checks = "passwords and keys in the page's code"

    def look(self, server: Server, timeout: int) -> list[Finding]:
        pages = [server.home, *(self._open(url, timeout) for url in own_scripts(server.home))]
        return [self._to_finding(form, page.url) for page in pages for form in secrets_in(page.text)]

    def _open(self, url: str, timeout: int) -> Page:
        try:
            return get(url, timeout, most=MOST_BYTES)
        except httpx.HTTPError as exc:
            raise ScanFailed(f"the script {url} could not be opened: {exc}") from exc

    def _to_finding(self, form: SecretForm, url: str) -> Finding:
        title = f"Every visitor gets a secret with the page: {form.name}"
        return self.finding(f"secret-in-page:{form.name}", title, form.severity, url)


def secrets_in(text: str) -> Iterator[SecretForm]:
    """Each form once, and the vague ones only when no known form explains the same secret."""
    seen: set[str] = set()
    for form in load_forms():
        found = {match[1] for match in re.finditer(form.looks_like, text) if is_real(match[1])}
        new = {secret for secret in found if not any(known in secret for known in seen)}
        seen |= new
        if new:
            yield form


def is_real(secret: str) -> bool:
    return len(set(secret)) >= VARIED and not EXAMPLES.search(secret)


def own_scripts(page: Page) -> list[str]:
    """Scripts from other sites are not this site's to fix."""
    links = Scripts()
    links.feed(page.text)
    urls = [urldefrag(urljoin(page.url, link)).url for link in links.found]
    return [url for url in dict.fromkeys(urls) if origin(url) == origin(page.url)][:MOST_SCRIPTS]


class Scripts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        facts = dict(attrs)
        link = facts.get("src") if tag == "script" else facts.get("href") if facts.get("rel") == "modulepreload" else ""
        if link:
            self.found.append(link)
