"""Asks if a site is yours, so Paraxyte may look for exposed files on it. `paraxyte check --server` asks it too.

    paraxyte setup server shop.com
    paraxyte setup server shop.com --forget      takes the answer back
"""
from __future__ import annotations

import argparse

from paraxyte.scripts._ask import ask_yes, need_person
from paraxyte.servers.visit import clean_address, site
from paraxyte.servers.yours import forget, is_yours, path, remember


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup server", description="Says that a site is yours.")
    parser.add_argument("site", help="its address, such as shop.com")
    parser.add_argument("--forget", action="store_true", help="take the answer back")
    args = parser.parse_args(argv)
    url = clean_address(args.site)
    if args.forget:
        forget(url)
        print(f"Forgotten. Paraxyte will ask again before it looks for exposed files on {site(url)}.")
    elif is_yours(url) or confirm(url):
        print(f"Paraxyte may look for exposed files on {site(url)}. Run: paraxyte check --server {args.site}")
    else:
        print(f"Paraxyte will not look for exposed files on {site(url)}. The other checks still work.")
    return 0


def confirm(url: str) -> bool:
    """Only a yes is kept, so after a no the question comes back next time."""
    need_person(f"run this in a terminal, or write {site(url)} on a line of its own in {path()}.")
    yes = ask_yes(f"Is {site(url)} yours, or do you have permission to check it?")
    if yes:
        remember(url)
    return yes
