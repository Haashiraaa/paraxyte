"""One check from start to finish. The terminal command and the Claude connector both start here."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

import paraxyte.explainers
import paraxyte.inspectors
import paraxyte.probes
import paraxyte.reporters
import paraxyte.sandboxes
import paraxyte.scanners
import paraxyte.sources  # noqa: F401  (importing the kinds registers their plug-ins)
from paraxyte.accounts.github import current_token
from paraxyte.config.settings import Settings
from paraxyte.engine.fix import try_fix
from paraxyte.engine.run import check, check_machine, check_server
from paraxyte.explainers.base import Explainer
from paraxyte.inspectors.base import Inspector
from paraxyte.newer import advice
from paraxyte.own import own_scanners
from paraxyte.probes.base import Probe
from paraxyte.sandboxes.base import Sandbox
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, Change, FixResult, Report
from paraxyte.servers.ssh import Ask, open_machine
from paraxyte.servers.visit import open_server
from paraxyte.servers.yours import is_yours
from paraxyte.sources.base import Source

PAGE_TIMEOUT = 15       # seconds for each request to a server


def find_source(github: bool, settings: Settings) -> Source:
    if github:
        return Source.get("github")({"token": current_token()})
    return Source.from_choice(settings.source)


def find_scanners(settings: Settings) -> list[Scanner]:
    """The person's own ones come along by themselves, unless the settings name the scanners to use."""
    own = [] if "scanners" in settings.model_fields_set else own_scanners()
    listed = {choice.name for choice in settings.scanners}
    extra = [Scanner.get(name)() for name in own if name not in listed]
    return [*(Scanner.from_choice(choice) for choice in settings.scanners), *extra]


def check_project(source: Source, target: str, budget: Budget, settings: Settings) -> Report:
    explainer = Explainer.from_choice(settings.explainer)
    with source.fetch(target) as project:
        now = datetime.now().astimezone()
        report = check(project, find_scanners(settings), explainer, budget, settings.scan_timeout, now)
    return replace(report, advice=advice([language.name for language in report.unread]))


def check_live(address: str, budget: Budget, settings: Settings) -> Report:
    """Looks at a running server from the outside."""
    probes = [Probe.from_choice(choice) for choice in settings.probes]
    explainer = Explainer.from_choice(settings.explainer)
    server = open_server(address)
    server = replace(server, yours=is_yours(server.url))
    now = datetime.now().astimezone()
    return check_server(server, probes, explainer, budget, PAGE_TIMEOUT, now)


def check_inside(target: str, budget: Budget, settings: Settings, ask: Ask | None = None) -> Report:
    """Looks at a server from the inside, over SSH. `ask` gets the password for sudo from the person."""
    inspectors = [Inspector.from_choice(choice) for choice in settings.inspectors]
    explainer = Explainer.from_choice(settings.explainer)
    machine = open_machine(target, ask)
    now = datetime.now().astimezone()
    return check_machine(machine, inspectors, explainer, budget, PAGE_TIMEOUT, now)


def check_fix(source: Source, target: str, changes: Sequence[Change], settings: Settings) -> FixResult:
    scanners = find_scanners(settings)
    sandbox = Sandbox.from_choice(settings.sandbox)
    with source.fetch(target) as project:
        return try_fix(project, changes, scanners, sandbox, settings.scan_timeout)
