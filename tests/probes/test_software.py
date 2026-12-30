"""Known holes in server programs. The answers of osv.dev are recorded: no test asks it."""
from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.probes import software
from paraxyte.probes.software import Software
from paraxyte.schemas import Finding, Note, Page, Server, Severity


def hole(name: str, severity: str, *fixes: str, aliases: tuple[str, ...] = ()) -> dict[str, Any]:
    events = [{"introduced": "0"}, *({"fixed": fix} for fix in fixes)]
    affected = [{"ranges": [{"type": "GIT", "events": [{"fixed": "9a3a981d"}]}, {"type": "SEMVER", "events": events}]}]
    return {"id": name, "aliases": list(aliases), "database_specific": {"severity": severity}, "affected": affected}


def look(monkeypatch: pytest.MonkeyPatch, holes: list[dict[str, Any]], *headers: tuple[str, str]) -> tuple[list[Any], list[Any]]:
    """What is found, and what osv.dev was asked."""
    asked: list[Any] = []

    def post(url: str, json: Any, timeout: int) -> httpx.Response:
        asked.append(json)
        return httpx.Response(200, json={"vulns": holes} if holes else {}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    server = Server("https://shop.test", Page("https://shop.test", 200, headers, ""))
    return list(Software().look(server, 5)), asked


def test_an_old_version_is_found_and_the_nearest_repair_named(monkeypatch: pytest.MonkeyPatch):
    holes = [hole("A", "Critical", "1.30.7", "1.31.9"), hole("B", "Low", "1.20.1"), hole("C", "High", "1.16.0")]
    [found], asked = look(monkeypatch, holes, ("server", "nginx/1.18.0"))
    assert isinstance(found, Finding)
    assert (found.title, found.severity) == ("nginx 1.18.0 may have 3 known security holes", Severity.HIGH)
    assert found.advice.startswith("Update nginx to 1.30.7 or newer.")
    assert asked == [{"package": {"ecosystem": "Bitnami", "name": "nginx"}, "version": "1.18.0"}]
    assert "shop.test" not in json.dumps(asked)


def test_a_system_that_repairs_without_a_new_number_counts_less(monkeypatch: pytest.MonkeyPatch):
    [found], _ = look(monkeypatch, [hole("A", "Critical", "1.30.7")], ("server", "nginx/1.18.0 (Ubuntu)"))
    assert found.severity is Severity.MEDIUM and found.advice.startswith("Install the updates of your system.")


def test_one_hole_with_two_names_counts_once(monkeypatch: pytest.MonkeyPatch):
    holes = [hole("GHSA-1", "HIGH", "22.0.0", aliases=("CVE-1", "PYSEC-1")), hole("PYSEC-1", "", "22.0.0", aliases=("CVE-1",))]
    [found], _ = look(monkeypatch, holes, ("server", "gunicorn/20.0.4"))
    assert "1 known security hole" in found.title


def test_a_mistake_in_the_list_blames_nobody(monkeypatch: pytest.MonkeyPatch):
    found, asked = look(monkeypatch, [hole("BIT-nginx-2025-1695", "Medium")], ("server", "nginx/1.31.11"))
    assert found == [] and asked


def test_every_program_that_is_shown_is_looked_up(monkeypatch: pytest.MonkeyPatch):
    headers = ("server", "Apache/2.4.6 (CentOS) OpenSSL/1.0.2k-fips"), ("x-powered-by", "PHP/8.1.2-1ubuntu2.14")
    found, asked = look(monkeypatch, [], *headers)
    assert [question["package"]["name"] for question in asked] == ["apache", "php"]
    assert [note.text for note in found] == ["Not checked for known security holes: OpenSSL 1.0.2."]


@pytest.mark.parametrize("headers", [(), (("server", "nginx"),), (("server", "cloudflare"), ("x-powered-by", "Express"))])
def test_a_hidden_version_is_not_a_clean_result(monkeypatch: pytest.MonkeyPatch, headers: tuple[tuple[str, str], ...]):
    [note], asked = look(monkeypatch, [], *headers)
    assert isinstance(note, Note) and "nobody looked" in note.text and not asked


def test_without_internet_it_did_not_run(monkeypatch: pytest.MonkeyPatch):
    def offline(*_: object, **__: object) -> None:
        raise httpx.ConnectError("no internet")

    look(monkeypatch, [])
    monkeypatch.setattr(software.httpx, "post", offline)
    server = Server("https://shop.test", Page("https://shop.test", 200, (("server", "nginx/1.18.0"),), ""))
    with pytest.raises(ScanFailed, match=r"osv\.dev"):
        Software().look(server, 5)
