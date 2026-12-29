from __future__ import annotations

import tomllib
from pathlib import Path

import httpx
import pytest

import paraxyte.scanners  # noqa: F401
from paraxyte import newer
from paraxyte.scanners.base import Scanner

ask = newer.ask         # the real one: conftest replaces it in every test


def says(monkeypatch: pytest.MonkeyPatch, version: str, keywords: str | None) -> None:
    request = httpx.Request("GET", newer.PAGE)
    page = {"info": {"version": version, "keywords": keywords}}
    monkeypatch.setattr(httpx, "get", lambda *_, **__: httpx.Response(200, json=page, request=request))
    monkeypatch.setattr(newer, "ask", ask)


def test_a_newer_version_that_reads_it(monkeypatch: pytest.MonkeyPatch):
    says(monkeypatch, "999.0", "security, checks-python, checks-go")
    update, add = newer.advice(["Go", "C#"])
    assert update == "Paraxyte 999.0 can check Go. Update with: pipx upgrade paraxyte"
    assert "No version of Paraxyte checks C# yet" in add and add.endswith("setup plugin csharp")


@pytest.mark.parametrize(("version", "keywords"), [("0.0.1", "checks-go"), ("999.0", None)])
def test_updating_is_not_suggested_when_it_does_not_help(monkeypatch: pytest.MonkeyPatch, version: str, keywords: str | None):
    says(monkeypatch, version, keywords)
    assert len(newer.advice(["Go"])) == 1 and "upgrade" not in newer.advice(["Go"])[0]


def test_without_internet_nothing_is_claimed(monkeypatch: pytest.MonkeyPatch):
    def offline(*_: object, **__: object) -> None:
        raise httpx.ConnectError("no internet")

    monkeypatch.setattr(httpx, "get", offline)
    assert ask() is None
    assert "may be able to" in newer.advice(["Go"])[0]


def test_a_language_that_the_settings_leave_out():
    assert newer.advice(["Python"]) == ["Your settings leave out the scanners that read Python."]
    assert newer.advice([]) == []


def test_pypi_is_told_every_language_that_is_read():
    """Older versions find out from these keywords that an update helps."""
    project = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    built_in = [scanner for scanner in map(Scanner.get, Scanner.names()) if scanner.__module__.startswith("paraxyte.")]
    reads = {f"checks-{language.lower()}" for scanner in built_in for language in scanner.languages}
    assert {word for word in project["keywords"] if word.startswith("checks-")} == reads
