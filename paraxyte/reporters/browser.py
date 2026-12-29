"""Saves the report as one web page and opens it. Nothing leaves the computer."""
from __future__ import annotations

import re
import webbrowser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

from haashi.utility import FileHandler
from jinja2 import Environment, PackageLoader, StrictUndefined
from pydantic import BaseModel

from paraxyte.config.settings import home
from paraxyte.reporters.base import Reporter
from paraxyte.reporters.scene import scene
from paraxyte.schemas import Budget, Report, Severity
from paraxyte.wording import limits, not_read, not_run, plural, verdict, where

FONTS = Path(__file__).parent / "fonts"
SCRIPT = Path(__file__).parent / "templates" / "scene.js"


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
    script = SCRIPT.read_text(encoding="utf-8")
    return pages.get_template("report.html").render(
        report=report,
        scene=scene(report),
        script=script,
        script_hash=b64encode(sha256(script.encode()).digest()).decode(),
        font=font,
        verdict=verdict(report),
        limits=limits,
        where=where,
        plural=plural,
        not_run=not_run(report.skipped),
        not_read=not_read(report),
        severities=list(Severity),
        show_paid=report.budget is not Budget.FREE,
    )


def font(name: str) -> str:
    """The font itself, inside the page, so that opening a report asks nothing of the internet."""
    return b64encode((FONTS / f"{name}.woff2").read_bytes()).decode()
