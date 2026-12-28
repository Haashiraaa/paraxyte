"""Headers and cookies: does the server switch on the protections that browsers offer?"""
from __future__ import annotations

import re
from collections.abc import Iterator

import httpx

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.probes.base import Probe
from paraxyte.schemas import Finding, Page, Server, Severity
from paraxyte.servers.visit import get

STRANGER = "https://paraxyte.invalid"       # a site that cannot exist, so no real one can be on a list
LOGIN = re.compile(r"sess|auth|token|jwt|login|remember", re.IGNORECASE)
READ_BY_SCRIPTS = re.compile(r"csrf|xsrf", re.IGNORECASE)       # these have to be readable


class Headers(Probe):
    name = "headers"
    checks = "browser protections and cookies"

    def look(self, server: Server, timeout: int) -> list[Finding]:
        try:
            asked = get(server.home.url, timeout, {"Origin": STRANGER})
        except httpx.HTTPError as exc:
            raise ScanFailed(f"the home page could not be opened again: {exc}") from exc
        found = [*missing(server), *open_to_strangers(asked), *versions(server.home), *cookies(server)]
        return [self.finding(topic, title, severity, server.url) for topic, title, severity in found]


Problem = tuple[str, str, Severity]


def missing(server: Server) -> Iterator[Problem]:
    policy = server.home.header("content-security-policy").lower()
    if not policy:
        yield "no-content-policy", "No Content-Security-Policy", Severity.LOW
    if "frame-ancestors" not in policy and not server.home.header("x-frame-options"):
        yield "can-be-framed", "Other sites can show this site inside theirs", Severity.MEDIUM
    if server.home.header("x-content-type-options").lower() != "nosniff":
        yield "type-guessing", "Browsers may guess what a file is", Severity.LOW
    if server.url.startswith("https://") and not remembers_https(server.home):
        yield "no-hsts", "Browsers are not told to always use encryption", Severity.MEDIUM


def remembers_https(page: Page) -> bool:
    age = re.search(r"max-age=\"?(\d+)", page.header("strict-transport-security"), re.IGNORECASE)
    return bool(age and int(age[1]) > 0)


def open_to_strangers(page: Page) -> Iterator[Problem]:
    allowed = page.header("access-control-allow-origin") == STRANGER
    if allowed and page.header("access-control-allow-credentials").lower() == "true":
        yield "open-cors", "Any site can read this one as the visitor who is signed in", Severity.HIGH


def versions(page: Page) -> Iterator[Problem]:
    shown = [page.header(name) for name in ("server", "x-powered-by")]
    exact = [text for text in shown if re.search(r"/\d|\d\.\d", text)]
    if exact:
        yield "version-shown", f"The server tells everyone its version: {', '.join(exact)[:80]}", Severity.LOW


def cookies(server: Server) -> Iterator[Problem]:
    for value in server.home.headers_named("set-cookie"):
        name = value.split("=")[0].strip()
        flags = {part.split("=")[0].strip().lower() for part in value.split(";")[1:]}
        lacks = [flag for flag in wanted(name, server) if flag.lower() not in flags]
        if lacks:
            severity = Severity.MEDIUM if LOGIN.search(name) else Severity.LOW
            yield f"weak-cookie:{name}", f"The cookie {name[:40]} lacks {' and '.join(lacks)}", severity


def wanted(name: str, server: Server) -> Iterator[str]:
    if server.url.startswith("https://"):
        yield "Secure"
    if LOGIN.search(name) and not READ_BY_SCRIPTS.search(name):
        yield "HttpOnly"
