"""One check from start to finish. The terminal command and the Claude connector both start here."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

import paraxyte.explainers
import paraxyte.probes
import paraxyte.reporters
import paraxyte.sandboxes
import paraxyte.scanners
import paraxyte.sources  # noqa: F401  (importing the kinds registers their plug-ins)
from paraxyte.accounts.github import current_token
from paraxyte.config.settings import Settings
from paraxyte.engine.fix import try_fix
from paraxyte.engine.run import check, check_server
from paraxyte.explainers.base import Explainer
from paraxyte.probes.base import Probe
from paraxyte.sandboxes.base import Sandbox
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Change, FixResult, Report
from paraxyte.servers.proof import is_proven
from paraxyte.servers.visit import open_server
from paraxyte.sources.base import Source

PAGE_TIMEOUT = 15       # seconds for each request to a server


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


def check_live(address: str, budget: Budget, settings: Settings) -> Report:
    """Looks at a running server from the outside."""
    probes = [Probe.from_choice(choice) for choice in settings.probes]
    explainer = Explainer.from_choice(settings.explainer)
    key = settings.server_key.get_secret_value() if settings.server_key else ""
    server = open_server(address)
    server = replace(server, proven=is_proven(server, key))
    now = datetime.now().astimezone()
    return check_server(server, probes, explainer, budget, PAGE_TIMEOUT, now)


def check_fix(source: Source, target: str, changes: Sequence[Change], settings: Settings) -> FixResult:
    scanners = [Scanner.from_choice(choice) for choice in settings.scanners]
    sandbox = Sandbox.from_choice(settings.sandbox)
    with source.fetch(target) as project:
        return try_fix(project, changes, scanners, sandbox, settings.scan_timeout)
