from __future__ import annotations

import pytest

from paraxyte.exceptions.errors import ServerError
from paraxyte.servers.visit import clean_address, on_this_computer, open_server
from paraxyte.servers.yours import forget, is_yours, remember
from tests.servers.practice import serve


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
def test_only_this_computer_needs_no_answer(url: str, here: bool):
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


def test_a_yes_is_kept_for_that_site_only():
    assert not is_yours("https://shop.test")
    remember("https://www.shop.test")
    assert is_yours("https://shop.test") and is_yours("http://www.shop.test:8080")
    assert not is_yours("https://other.test") and not is_yours("https://shop.test.evil.test")
    forget("https://shop.test")
    assert not is_yours("https://shop.test")


def test_this_computer_needs_no_yes():
    assert is_yours("http://localhost:8000")
