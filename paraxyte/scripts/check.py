"""Checks a project and opens the report.

    paraxyte check                      the current folder
    paraxyte check ../shop --budget some --no-open
    paraxyte check --github             pick one of your repositories
    paraxyte check --github owner/name  any public one, or a private one of yours
"""
from __future__ import annotations

import argparse

from paraxyte.app import check_project, find_source
from paraxyte.config.settings import Settings, get_settings
from paraxyte.reporters.base import Reporter
from paraxyte.schemas import Budget, PluginChoice
from paraxyte.scripts._pick import pick, pick_budget


def parse(argv: list[str], settings: Settings) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="paraxyte check", description="Checks a project.")
    parser.add_argument("project", nargs="?", help="the folder (default: this one), or owner/name")
    parser.add_argument("--github", action="store_true", help="check a repository on GitHub")
    parser.add_argument(
        "--budget", type=Budget, choices=list(Budget), help=f"what you can spend on fixes (default: {settings.budget})",
    )
    parser.add_argument("--no-open", action="store_true", help="save the report without opening it")
    return parser.parse_args(argv)


def reporter(choice: PluginChoice, no_open: bool) -> Reporter:
    quiet = {"open": False} if no_open and choice.name == "browser" else {}
    return Reporter.get(choice.name)({**choice.settings, **quiet})


def main(argv: list[str]) -> int:
    settings = get_settings()
    args = parse(argv, settings)
    reporters = [reporter(choice, args.no_open) for choice in settings.reporters]
    source = find_source(args.github, settings)
    if args.github and not args.project:
        args.project = pick(source)
        args.budget = args.budget or pick_budget(settings.budget)
    print("Checking...")
    report = check_project(source, args.project or ".", args.budget or settings.budget, settings)
    for each in reporters:
        each.show(report)
    return 0
