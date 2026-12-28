"""Checks a project or a running site, and opens the report.

    paraxyte check                      the current folder
    paraxyte check ../shop --budget some --no-open
    paraxyte check --github             pick one of your repositories
    paraxyte check --github owner/name  any public one, or a private one of yours
    paraxyte check --server shop.com    a running site, from the outside
"""
from __future__ import annotations

import argparse

from paraxyte.app import check_live, check_project, find_source
from paraxyte.config.settings import Settings, get_settings
from paraxyte.exceptions.errors import ServerError
from paraxyte.reporters.base import Reporter
from paraxyte.schemas import Budget, PluginChoice, Report
from paraxyte.scripts._pick import pick


def parse(argv: list[str], settings: Settings) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="paraxyte check", description="Checks a project.")
    parser.add_argument("project", nargs="?", help="the folder (default: this one), owner/name, or an address")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--server", action="store_true", help="look at a running site from the outside")
    where.add_argument("--github", action="store_true", help="check a repository on GitHub")
    parser.add_argument(
        "--budget", type=Budget, choices=list(Budget), default=settings.budget,
        help="what you can spend on fixes",
    )
    parser.add_argument("--no-open", action="store_true", help="save the report without opening it")
    return parser.parse_args(argv)


def reporter(choice: PluginChoice, no_open: bool) -> Reporter:
    quiet = {"open": False} if no_open and choice.name == "browser" else {}
    return Reporter.get(choice.name)({**choice.settings, **quiet})


def run(args: argparse.Namespace, settings: Settings) -> Report:
    if args.server:
        if not args.project:
            raise ServerError("say which site, for example: paraxyte check --server shop.com")
        print("Looking...")
        return check_live(args.project, args.budget, settings)
    source = find_source(args.github, settings)
    target = args.project or (pick(source) if args.github else ".")
    print("Checking...")
    return check_project(source, target, args.budget, settings)


def main(argv: list[str]) -> int:
    settings = get_settings()
    args = parse(argv, settings)
    reporters = [reporter(choice, args.no_open) for choice in settings.reporters]
    report = run(args, settings)
    for each in reporters:
        each.show(report)
    return 0
