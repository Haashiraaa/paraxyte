"""Checks a project or a running site, and opens the report.

    paraxyte check                      the current folder
    paraxyte check ../shop --budget some --no-open
    paraxyte check --github             pick one of your repositories
    paraxyte check --github owner/name  any public one, or a private one of yours
    paraxyte check --server shop.com    a running site, from the outside
    paraxyte check --vps me@shop.com    the server itself, from the inside, over SSH
"""
from __future__ import annotations

import argparse

from paraxyte.app import check_inside, check_live, check_project, find_source
from paraxyte.config.settings import Settings, get_settings
from paraxyte.exceptions.errors import ServerError
from paraxyte.reporters.base import Reporter
from paraxyte.schemas import Budget, PluginChoice, Report
from paraxyte.scripts._ask import ask_hidden, is_person
from paraxyte.scripts._pick import pick, pick_budget
from paraxyte.scripts.setup.server import confirm
from paraxyte.servers.visit import clean_address
from paraxyte.servers.yours import is_yours


def parse(argv: list[str], settings: Settings) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="paraxyte check", description="Checks a project.")
    parser.add_argument("project", nargs="?", help="the folder (default: this one), owner/name, an address, or a login")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--server", action="store_true", help="look at a running site from the outside")
    where.add_argument("--vps", action="store_true", help="look at how a server is locked down, over your SSH login")
    where.add_argument("--github", action="store_true", help="check a repository on GitHub")
    parser.add_argument(
        "--budget", type=Budget, choices=list(Budget), help=f"what you can spend on fixes (default: {settings.budget})",
    )
    parser.add_argument("--no-open", action="store_true", help="save the report without opening it")
    return parser.parse_args(argv)


def reporter(choice: PluginChoice, no_open: bool) -> Reporter:
    quiet = {"open": False} if no_open and choice.name == "browser" else {}
    return Reporter.get(choice.name)({**choice.settings, **quiet})


def run(args: argparse.Namespace, settings: Settings) -> Report:
    if args.server or args.vps:
        return look(args, args.budget or settings.budget, settings)
    source = find_source(args.github, settings)
    if args.github and not args.project:
        args.project = pick(source)
        args.budget = args.budget or pick_budget(settings.budget)
    print("Checking...")
    return check_project(source, args.project or ".", args.budget or settings.budget, settings)


def look(args: argparse.Namespace, budget: Budget, settings: Settings) -> Report:
    if not args.project:
        what = "server, for example: paraxyte check --vps me@shop.com" if args.vps else "site, for example: paraxyte check --server shop.com"
        raise ServerError(f"say which {what}")
    if args.server:
        ask_if_yours(args.project, settings)
    print("Looking...")
    if args.vps:
        return check_inside(args.project, budget, settings, ask_for_sudo if is_person() else None)
    return check_live(args.project, budget, settings)


def ask_for_sudo(target: str) -> str:
    print("Some settings can only be read with sudo. Your password is used once and not saved.")
    return ask_hidden(f"Your password on {target} (Enter to go on without)")


def ask_if_yours(address: str, settings: Settings) -> None:
    """Only the exposed check needs the answer. Without one it is left out, and the report says so."""
    url = clean_address(address)
    wanted = any(choice.name == "exposed" for choice in settings.probes)
    if wanted and is_person() and not is_yours(url):
        confirm(url)


def main(argv: list[str]) -> int:
    settings = get_settings()
    args = parse(argv, settings)
    reporters = [reporter(choice, args.no_open) for choice in settings.reporters]
    report = run(args, settings)
    for each in reporters:
        each.show(report)
    return 0
