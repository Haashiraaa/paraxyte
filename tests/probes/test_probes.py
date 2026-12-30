"""Every probe, tried on real servers that run on this computer."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from paraxyte.exceptions.errors import ScanFailed, SiteNotYours
from paraxyte.probes import encryption
from paraxyte.probes.base import Probe
from paraxyte.probes.encryption import Encryption
from paraxyte.probes.exposed import Exposed, load_paths
from paraxyte.probes.headers import Headers
from paraxyte.schemas import Finding, Page, Server
from paraxyte.servers.visit import open_server
from tests.servers.practice import certificate, serve, tls_server

needs_openssl = pytest.mark.skipif(not shutil.which("openssl"), reason="openssl makes the certificates")
HOME = (200, [], "<h1>Shop</h1>")
GOOD = [
    ("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'"),
    ("X-Content-Type-Options", "nosniff"),
    ("Strict-Transport-Security", "max-age=86400"),
    ("Set-Cookie", "sessionid=1; Secure; HttpOnly; SameSite=Lax"),
    ("Set-Cookie", "csrftoken=1; Secure; SameSite=Lax"),
    ("Server", "nginx"),
]
BAD = [
    ("Access-Control-Allow-Origin", "{origin}"),
    ("Access-Control-Allow-Credentials", "true"),
    ("Set-Cookie", "sessionid=1; Path=/"),
    ("X-Powered-By", "Flask/3.1.0"),
]


def topics(probe: Probe, address: str, yours: bool = True) -> set[str]:
    server = open_server(address)
    found = probe.look(Server(server.url, server.home, yours), 5)
    return {f.topic for f in found if isinstance(f, Finding)}


def test_headers_of_a_careless_site():
    with serve({"/": (200, BAD, "")}) as (address, _):
        assert topics(Headers(), address) == {
            "no-content-policy", "can-be-framed", "type-guessing", "open-cors", "version-shown",
            "weak-cookie:sessionid",
        }


@needs_openssl
def test_headers_of_a_careful_site(tmp_path: Path):
    with serve({"/": (200, GOOD, "")}, tls_server(certificate(tmp_path))) as (address, _):
        assert topics(Headers(), address) == set()


@needs_openssl
def test_an_encrypted_site_needs_more(tmp_path: Path):
    with serve({"/": (200, BAD, "")}, tls_server(certificate(tmp_path))) as (address, _):
        assert "no-hsts" in topics(Headers(), address)


@needs_openssl
@pytest.mark.parametrize(("days", "old", "expected"), [
    (90, False, set()), (90, True, {"old-encryption"}), (5, False, {"certificate-ends-soon"}),
])
def test_encryption(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, days: int, old: bool, expected: set[str]):
    cert = certificate(tmp_path, days)
    monkeypatch.setenv("SSL_CERT_FILE", str(cert.with_suffix(".crt")))      # trusts this one
    with serve({"/": HOME}, tls_server(cert, old)) as (address, _):
        assert topics(Encryption(), address) == expected


@needs_openssl
def test_a_certificate_that_browsers_refuse(tmp_path: Path):
    with serve({"/": HOME}, tls_server(certificate(tmp_path))) as (address, _):
        assert topics(Encryption(), address) == {"bad-certificate"}


def test_a_live_site_without_encryption():
    server = Server("http://shop.test", Page("http://shop.test", 200, (), ""))
    assert [f.topic for f in Encryption().look(server, 5)] == ["no-encryption"]


def test_encryption_is_not_judged_on_this_computer():
    with serve({"/": HOME}) as (address, _), pytest.raises(ScanFailed, match="live address"):
        topics(Encryption(), address)


REAL = {
    "/.env": "# keys\nSECRET_KEY=abc\n",
    "/.git/HEAD": "ref: refs/heads/main\n",
    "/settings.py": "import os\nDEBUG = True\n",
    "/config.py": "SECRET_KEY = 'x'\n",
    "/app.py": "from flask import Flask\n",
    "/docker-compose.yml": "services:\n  db:\n",
    "/db.sqlite3": "SQLite format 3\0",
    "/backup.sql": "CREATE TABLE users (id int);",
    "/dump.sql": "-- PostgreSQL database dump",
    "/console": "<script>var __debugger__</script>",
    "/server-status": "<title>Apache Status</title><h1>Apache Server Status for shop</h1>",
    "/openapi.json": '{"openapi":"3.1.0"}',
    "/.env.production": "SECRET_KEY=abc\n",
    "/.env.local": "SECRET_KEY=abc\n",
    "/.env.backup": "export SECRET_KEY=abc\n",
    "/.aws/credentials": "[default]\naws_access_key_id = abc\n",
    "/credentials.json": '{"type": "service_account", "private_key": "abc"}',
    "/id_rsa": "-----BEGIN OPENSSH PRIVATE KEY-----\nabc",
    "/server.key": "-----BEGIN PRIVATE KEY-----\nabc",
    "/local_settings.py": "DEBUG = True\n",
    "/main.py": "from fastapi import FastAPI\n",
    "/compose.yaml": "services:\n  db:\n",
    "/backup.zip": b"PK\x03\x04\x14\x00",
    "/backup.tar.gz": b"\x1f\x8b\x08\x00\xff",
    "/database.sql": "INSERT INTO users VALUES (1);",
    "/db.sql": "-- MySQL database dump",
    "/database.db": "SQLite format 3\0",
    "/users.csv": "id,Full name,e-mail\n1,Ada,ada@shop.test\n",
    "/debug.log": "2026-01-02 03:04:05 ERROR no such user\n",
}


def test_every_exposed_file_is_found():
    pages = {path: (200, [], text) for path, text in REAL.items()}
    pages["*"] = (404, [], "You're seeing this error because you have <code>DEBUG = True</code>")
    with serve({**pages, "/": HOME}) as (address, _):
        server = open_server(address)
        found = Exposed().look(Server(server.url, server.home, True), 5)
    assert {f.file.removeprefix(address) for f in found} == {path.path for path in load_paths()}
    assert not any("abc" in f.title for f in found)


@pytest.mark.parametrize("status", [200, 404])
def test_a_site_that_answers_everything_alike_is_clean(status: int):
    page = "<!doctype html><html><head><title>Shop = nice</title></head><body>import duties</body></html>"
    with serve({"/": HOME, "*": (status, [], page)}) as (address, _):
        assert topics(Exposed(), address) == set()


def test_nothing_is_tried_on_a_site_that_is_not_yours():
    with serve({"/": HOME}) as (address, asked), pytest.raises(SiteNotYours, match="paraxyte setup server"):
        topics(Exposed(), address, yours=False)
    assert asked == ["/"]


@pytest.mark.parametrize(("ends_at", "expected"), [
    ("http://shop.test", ["unencrypted-visits"]), ("https://shop.test", []),
])
def test_the_door_without_encryption(monkeypatch: pytest.MonkeyPatch, ends_at: str, expected: list[str]):
    """The one place a stand-in is used: a test cannot open port 80."""
    monkeypatch.setattr(encryption, "follow", lambda url, _: Page(ends_at, 200, (), ""))
    found = Encryption()._plain_door(Server(ends_at, Page(ends_at, 200, (), "")), "shop.test", 5)
    assert [finding.topic for finding in found] == expected
