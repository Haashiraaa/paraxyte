"""Proof that a server belongs to the person checking it.

Each site gets its own code, made from a key that stays on this computer. Whoever can put that code on the
site controls it. Seeing the code does not help anyone else: their own key gives them another one."""
from __future__ import annotations

import hashlib
import hmac

import httpx

from paraxyte.exceptions.errors import ProofMissing
from paraxyte.schemas import Server
from paraxyte.servers.visit import get, on_this_computer, site

FILE = "/.well-known/paraxyte.txt"


def code_for(url: str, key: str) -> str:
    return hmac.new(key.encode(), site(url).encode(), hashlib.sha256).hexdigest()[:40]


def tag_for(code: str) -> str:
    return f'<meta name="paraxyte" content="{code}">'


def is_proven(server: Server, key: str, timeout: float = 15) -> bool:
    if on_this_computer(server.url):
        return True
    if not key:
        return False
    code = code_for(server.url, key)
    if tag_for(code) in server.home.text:
        return True
    try:
        page = get(server.url + FILE, timeout)
    except httpx.HTTPError:
        return False
    return page.status == 200 and page.text.strip() == code


def need_proof(server: Server) -> None:
    if not server.proven:
        command = f"paraxyte setup server {site(server.url)}"
        raise ProofMissing(f"it only runs on a server you have shown to be yours. Run `{command}` to see how.")
