"""Saves the report as one web page and opens it. Nothing leaves the computer."""
from __future__ import annotations

import re
import webbrowser
from pathlib import Path

from haashi.utility import FileHandler
from jinja2 import Environment, PackageLoader, StrictUndefined
from pydantic import BaseModel

from paraxyte.config.settings import home
from paraxyte.reporters.base import Reporter
from paraxyte.schemas import Budget, Category, Report, Severity
from paraxyte.wording import limits, plural, verdict, where


class BrowserSettings(BaseModel):
    open: bool = True


class Browser(Reporter):
    name = "browser"
    settings_model = BrowserSettings
    settings: BrowserSettings

    def show(self, report: Report) -> None:
        path = save(report)
        print(f"\nFull report: {path}")
        if self.settings.open:
            webbrowser.open(path.as_uri())


def save(report: Report) -> Path:
    path = report_path(report)
    FileHandler().save_txt(render(report), path)
    return path


def report_path(report: Report) -> Path:
    """Outside the project, so a report full of security holes is never committed by accident."""
    safe_name = re.sub(r"[^\w.-]+", "-", report.project)
    return home() / "reports" / f"{safe_name}-{report.checked_at:%Y%m%d-%H%M%S}.html"


def render(report: Report) -> str:
    # autoescape: titles and code come from the project and must never run as part of the page
    pages = Environment(
        loader=PackageLoader("paraxyte", "reporters/templates"),
        autoescape=True,
        undefined=StrictUndefined,
    )
    return pages.get_template("report.html").render(
        report=report,
        verdict=verdict(report),
        limits=limits,
        where=where,
        plural=plural,
        severities=list(Severity),
        categories=[c for c in Category if any(i.finding.category is c for i in report.issues)],
        show_paid=report.budget is not Budget.FREE,
    )
