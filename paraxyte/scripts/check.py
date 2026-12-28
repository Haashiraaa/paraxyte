"""Checks a project and opens the report.

    paraxyte check                      the current folder
    paraxyte check ../shop --budget some --no-open
    paraxyte check --github             pick one of your repositories
    paraxyte check --github owner/name  any public one, or a private one of yours
"""
from __future__ import annotations

import argparse
from datetime import datetime

import paraxyte.explainers
import paraxyte.reporters
import paraxyte.scanners
import paraxyte.sources  # noqa: F401  (importing the kinds registers their plug-ins)
from paraxyte.config.settings import Settings, get_settings
from paraxyte.engine.run import check
from paraxyte.explainers.base import Explainer
from paraxyte.reporters.base import Reporter
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, PluginChoice, Report
from paraxyte.scripts._pick import pick
from paraxyte.sources.base import Source


def parse(argv: list[str], settings: Settings) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="paraxyte check", description="Checks a project.")
    parser.add_argument("project", nargs="?", help="the folder (default: this one), or owner/name")
    parser.add_argument("--github", action="store_true", help="check a repository on GitHub")
    parser.add_argument(
        "--budget", type=Budget, choices=list(Budget), default=settings.budget,
        help="what you can spend on fixes",
    )
    parser.add_argument("--no-open", action="store_true", help="save the report without opening it")
    return parser.parse_args(argv)


def find_source(github: bool, settings: Settings) -> Source:
    if github:
        return Source.get("github")({"token": settings.github_token})
    return Source.from_choice(settings.source)


def run(source: Source, target: str, budget: Budget, settings: Settings) -> Report:
    scanners = [Scanner.from_choice(choice) for choice in settings.scanners]
    explainer = Explainer.from_choice(settings.explainer)
    with source.fetch(target) as project:
        print(f"Checking {project.name}...")
        now = datetime.now().astimezone()
        return check(project, scanners, explainer, budget, settings.scan_timeout, now)


def reporter(choice: PluginChoice, no_open: bool) -> Reporter:
    quiet = {"open": False} if no_open and choice.name == "browser" else {}
    return Reporter.get(choice.name)({**choice.settings, **quiet})


def main(argv: list[str]) -> int:
    settings = get_settings()
    args = parse(argv, settings)
    reporters = [reporter(choice, args.no_open) for choice in settings.reporters]
    source = find_source(args.github, settings)
    target = args.project or (pick(source) if args.github else ".")
    report = run(source, target, args.budget, settings)
    for each in reporters:
        each.show(report)
    return 0
