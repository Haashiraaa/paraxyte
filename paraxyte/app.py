"""One check from start to finish. The terminal command and the Claude connector both start here."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

import paraxyte.explainers
import paraxyte.reporters
import paraxyte.sandboxes
import paraxyte.scanners
import paraxyte.sources  # noqa: F401  (importing the kinds registers their plug-ins)
from paraxyte.accounts.github import current_token
from paraxyte.config.settings import Settings
from paraxyte.engine.fix import try_fix
from paraxyte.engine.run import check
from paraxyte.explainers.base import Explainer
from paraxyte.sandboxes.base import Sandbox
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Change, FixResult, Report
from paraxyte.sources.base import Source


def find_source(github: bool, settings: Settings) -> Source:
    if github:
        return Source.get("github")({"token": current_token()})
    return Source.from_choice(settings.source)


def check_project(source: Source, target: str, budget: Budget, settings: Settings) -> Report:
    scanners = [Scanner.from_choice(choice) for choice in settings.scanners]
    explainer = Explainer.from_choice(settings.explainer)
    with source.fetch(target) as project:
        now = datetime.now().astimezone()
        return check(project, scanners, explainer, budget, settings.scan_timeout, now)


def check_fix(source: Source, target: str, changes: Sequence[Change], settings: Settings) -> FixResult:
    scanners = [Scanner.from_choice(choice) for choice in settings.scanners]
    sandbox = Sandbox.from_choice(settings.sandbox)
    with source.fetch(target) as project:
        return try_fix(project, changes, scanners, sandbox, settings.scan_timeout)
