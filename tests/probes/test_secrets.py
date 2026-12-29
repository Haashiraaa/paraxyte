"""Passwords and keys in what every visitor gets. The keys are put together here, so that no scanner takes them for real."""
from __future__ import annotations

import pytest

from paraxyte.probes.secrets import Secrets, load_forms, secrets_in
from paraxyte.servers.visit import open_server
from tests.servers.practice import serve

MIXED = "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
STRIPE = "sk_" + f"live_{MIXED}"
REAL = {
    "Stripe secret key": STRIPE,
    "Amazon (AWS) key": "AKIA" + "Q3EGZ7XKPLM2WVN8",
    "GitHub token": "ghp" + f"_{MIXED}",
    "OpenAI or Anthropic key": "sk-" + f"proj-{MIXED}",
    "Slack token": "xoxb" + f"-{MIXED}",
    "SendGrid key": "SG" + f".{MIXED}.{MIXED}",
    "private key": "-----BEGIN RSA " + f"PRIVATE KEY-----\n{MIXED}",
    "database password": "postgres://shop:" + "k7Qw!z92@db.shop.test/shop",
    "password or key": 'client_secret: "' + f'{MIXED}"',
    "password in a note": "<!-- TODO remove: admin login is admin / letmein123 -->",
}


@pytest.mark.parametrize("form", load_forms(), ids=lambda form: form.name)
def test_every_kind_is_found(form: object):
    name = getattr(form, "name", "")
    assert [found.name for found in secrets_in(f"<p>Hi</p>{REAL[name]}")] == [name]


@pytest.mark.parametrize("harmless", [
    'password: "Enter your password"', 'password:"auth.fields.password1"', "sk_" + "live_" + "x" * 24,
    "pk_" + f"live_{MIXED}", "postgres://user:password@localhost/db", "<!-- login is broken on Safari 17 -->",
    "<!-- password: required -->", "<!-- login form --><p>code: abc / letmein123</p>", 'secret_key = "changeme-12345"',
    'csrfToken: "' + f'{MIXED}"',
])
def test_what_is_not_a_secret(harmless: str):
    assert list(secrets_in(harmless)) == []


def test_a_known_key_is_one_problem():
    assert [form.name for form in secrets_in(f'secret_key = "{STRIPE}"')] == ["Stripe secret key"]


def test_the_sites_own_scripts_are_read_and_the_secret_is_never_shown():
    home = '<script src="/app.js#x"></script><script src="app.js"></script><script src="https://other.invalid/x.js"></script>'
    pages = {"/": (200, [], home), "/app.js": (200, [], " " * 300_000 + STRIPE)}
    with serve(pages) as (address, asked):
        found = Secrets().look(open_server(address), 5)
    assert asked == ["/", "/app.js"]
    assert [(f.topic, f.file) for f in found] == [("secret-in-page:Stripe secret key", f"{address}/app.js")]
    assert STRIPE not in repr(found)
