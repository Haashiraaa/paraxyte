"""Shows how to prove that a site is yours, so Paraxyte may look for exposed files on it.

    paraxyte setup server shop.com
    paraxyte setup server shop.com --rotate      makes new codes, for every site
"""
from __future__ import annotations

import argparse
import secrets

from paraxyte.config.env_file import save_secret
from paraxyte.config.settings import get_settings
from paraxyte.servers.proof import FILE, code_for, tag_for
from paraxyte.servers.visit import clean_address

HOW = """Do one of these on {url}, whichever is easier:

  Put this in the <head> of your home page:
    {tag}

  Or make {url}{file} show only this:
    {code}

Then run: paraxyte check --server {site}
The code is not a secret. It only works for this site, and only with Paraxyte on this computer."""


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup server", description="Proves a site is yours.")
    parser.add_argument("site", help="its address, such as shop.com")
    parser.add_argument("--rotate", action="store_true", help="make new codes, for every site")
    args = parser.parse_args(argv)
    url, key = clean_address(args.site), get_key(args.rotate)
    code = code_for(url, key)
    print(HOW.format(url=url, tag=tag_for(code), file=FILE, code=code, site=args.site))
    return 0


def get_key(rotate: bool) -> str:
    saved = get_settings().server_key
    if saved and saved.get_secret_value() and not rotate:
        return saved.get_secret_value()
    key = secrets.token_hex(32)
    save_secret("PARAXYTE_SERVER_KEY", key)
    return key
