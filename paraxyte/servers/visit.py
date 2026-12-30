"""Opens a server's pages the way a visitor's browser would, but slower and more carefully."""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urljoin, urlsplit

import httpx

from paraxyte.exceptions.errors import ServerError
from paraxyte.schemas import Page, Server

NAME = "Paraxyte (a security check by the owner of this server)"
MOST = 200_000                      # bytes read of one page, unless asked for more
REDIRECTS = (301, 302, 303, 307, 308)


def open_server(address: str, timeout: float = 15) -> Server:
    """Finds the home page. An address without http:// or https:// is tried with encryption first."""
    first = clean_address(address)
    addresses = [first] if "://" in address else [first, first.replace("https://", "http://", 1)]
    problem = ""
    for url in addresses:
        try:
            page = follow(url, timeout)
            return Server(url=origin(page.url), home=page)
        except httpx.HTTPError as exc:
            problem = problem or str(exc) or type(exc).__name__
    raise ServerError(f"{address} could not be reached: {problem}")


def clean_address(address: str) -> str:
    """Only the server's own address, without a page, as `https://shop.com`."""
    url = address if "://" in address else f"https://{address}"
    try:
        parts = urlsplit(url)
        usable = parts.scheme in ("http", "https") and parts.hostname and not parts.username
        assert parts.port != 0
    except (ValueError, AssertionError):
        usable = False
    if not usable or re.search(r"[\s\\]", address):
        raise ServerError(f"{address!r} is not a web address. Give one like shop.com or http://localhost:8000.")
    return origin(url)


def origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc.lower()}"


def follow(url: str, timeout: float) -> Page:
    """Follows redirects inside the same site only: another site was not what the person asked to check."""
    for _ in range(5):
        page = get(url, timeout)
        target = page.header("location")
        if page.status not in REDIRECTS or not target:
            return page
        url = urljoin(url, target)
        if site(url) != site(page.url):
            raise ServerError(f"{origin(page.url)} sends visitors to {origin(url)}. Check that address instead.")
    raise ServerError(f"{origin(url)} keeps sending visitors from one page to the next.")


def site(url: str) -> str:
    return (urlsplit(url).hostname or "").removeprefix("www.")


def get(url: str, timeout: float, headers: dict[str, str] | None = None, most: int = MOST) -> Page:
    """Certificates are not checked here: the encryption probe does, and the others still need the page."""
    sent = {"User-Agent": NAME, **(headers or {})}
    with (
        httpx.Client(verify=False, timeout=timeout, trust_env=False) as client,  # nosec B501
        client.stream("GET", url, headers=sent) as answer,
    ):
        body = b""
        for part in answer.iter_bytes():
            body += part
            if len(body) >= most:
                break
        found = tuple((name.lower(), value) for name, value in answer.headers.multi_items())
        return Page(url, answer.status_code, found, body[:most].decode("utf-8", errors="replace"))


def on_this_computer(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return host == "localhost"
