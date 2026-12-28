"""One check from start to finish. The terminal command and the Claude connector both start here."""
from __future__ import annotations

from datetime import datetime

import paraxyte.explainers
import paraxyte.reporters
import paraxyte.scanners
import paraxyte.sources  # noqa: F401  (importing the kinds registers their plug-ins)
from paraxyte.config.settings import Settings
from paraxyte.engine.run import check
from paraxyte.explainers.base import Explainer
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Report
from paraxyte.sources.base import Source


def find_source(github: bool, settings: Settings) -> Source:
    if github:
        return Source.get("github")({"token": settings.github_token})
    return Source.from_choice(settings.source)


def check_project(source: Source, target: str, budget: Budget, settings: Settings) -> Report:
    scanners = [Scanner.from_choice(choice) for choice in settings.scanners]
    explainer = Explainer.from_choice(settings.explainer)
    with source.fetch(target) as project:
        now = datetime.now().astimezone()
        return check(project, scanners, explainer, budget, settings.scan_timeout, now)
