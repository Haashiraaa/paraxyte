from __future__ import annotations

import pytest

from paraxyte.exceptions.errors import ServerError
from paraxyte.schemas import Page, Server
from paraxyte.servers import proof
from paraxyte.servers.proof import FILE, code_for, is_proven, tag_for
from paraxyte.servers.visit import clean_address, on_this_computer, open_server
from tests.servers.practice import serve

SITE = "https://shop.test"
KEY = "key"


@pytest.mark.parametrize(("typed", "address"), [
    ("shop.com", "https://shop.com"),
    ("Shop.com/basket?id=1", "https://shop.com"),
    ("http://localhost:8000/", "http://localhost:8000"),
])
def test_addresses(typed: str, address: str):
    assert clean_address(typed) == address


@pytest.mark.parametrize("typed", ["", "ftp://shop.com", "https://me:pass@shop.com", "shop .com", "a:99999", "file:///etc"])
def test_what_is_not_an_address(typed: str):
    with pytest.raises(ServerError, match="not a web address"):
        clean_address(typed)


@pytest.mark.parametrize(("url", "here"), [
    ("http://localhost:80", True), ("http://127.0.0.9", True), ("http://[::1]:8000", True),
    ("http://192.168.1.4", False), ("https://localhost.shop.com", False),
])
def test_only_this_computer_needs_no_proof(url: str, here: bool):
    assert on_this_computer(url) is here


def test_a_site_without_encryption_is_still_found():
    with serve({"/": (200, [], "Shop")}) as (address, _):
        assert open_server(address.removeprefix("http://")).url == address


def test_redirects_stay_on_the_site():
    with serve({"/": (302, [("Location", "/shop")], ""), "/shop": (200, [], "Shop")}) as (address, _):
        assert open_server(address).home.text == "Shop"
    with (
        serve({"/": (301, [("Location", "https://other.test/")], "")}) as (address, asked),
        pytest.raises(ServerError, match=r"other\.test"),
    ):
        open_server(address)
    assert asked == ["/"]


def test_nothing_there_is_said():
    with pytest.raises(ServerError, match="could not be reached"):
        open_server("http://localhost:9")


def shop(text: str = "") -> Server:
    return Server(SITE, Page(SITE, 200, (), text))


@pytest.fixture
def files(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """What the shop answers, as no test reaches a real site."""
    found: dict[str, str] = {}
    monkeypatch.setattr(proof, "get", lambda url, _: Page(url, 200, (), found.get(url, "<h1>Shop</h1>")))
    return found


def test_proof_by_tag(files: dict[str, str]):
    code = code_for(SITE, KEY)
    assert is_proven(shop(f"<head>{tag_for(code)}</head>"), KEY)
    assert not is_proven(shop(f"<p>{code}</p> &lt;meta name=&quot;paraxyte&quot; content=&quot;{code}&quot;&gt;"), KEY)


def test_proof_by_file(files: dict[str, str]):
    files[SITE + FILE] = code_for(SITE, KEY) + "\n"
    assert is_proven(shop(), KEY)
    assert not is_proven(shop(), "someone else's key")


def test_a_code_only_works_for_its_own_site(files: dict[str, str]):
    files[SITE + FILE] = code_for("https://other.test", KEY)
    assert not is_proven(shop(), KEY)
    assert code_for("https://www.shop.test", KEY) == code_for(SITE, KEY)


def test_no_key_is_never_proof(files: dict[str, str]):
    files[SITE + FILE] = code_for(SITE, "")
    assert not is_proven(shop(), "")
