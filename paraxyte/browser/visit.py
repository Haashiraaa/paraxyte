"""Opens a page in a real browser with no window, at the size of a phone and of a computer, and measures it.

It needs the `design` extra. The browser is the one from `paraxyte setup browser`, or one that is installed already."""
from __future__ import annotations

import re
import shutil
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any

from paraxyte.exceptions.errors import ScanFailed, ScannerMissing
from paraxyte.schemas import PageView, ScreenSize

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Page, Playwright

FOLDER = Path(__file__).parent
INSTALLED = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable")
SETTLE = 3000               # milliseconds a page gets to finish after it has loaded
SIZES = (ScreenSize("phone", 390, 844), ScreenSize("computer", 1280, 800))
LIBRARY = re.compile(r"error while loading shared libraries: ([^:\s]+)")
LEVELS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]       # what laws usually ask for


def install_command() -> str:
    """Adds the `design` extra to the copy of Paraxyte that is running: a person can have several."""
    if (Path(sys.prefix) / "pipx_metadata.json").is_file():
        return 'pipx install --force "paraxyte[design]"'
    python = f'"{sys.executable}"' if " " in sys.executable else sys.executable
    return f'{python} -m pip install "paraxyte[design]"'


def view_page(url: str, timeout: int, program: str = "") -> list[PageView]:
    """One view for each screen size."""
    try:
        from playwright.sync_api import Error, sync_playwright
    except ImportError as exc:
        raise ScannerMissing(f"it needs a browser. Run `{install_command()}`, then `paraxyte setup browser`.") from exc
    try:
        with sync_playwright() as playwright, start(playwright, program) as browser:
            return [view(browser, url, size, timeout) for size in SIZES]
    except Error as exc:
        raise ScanFailed(f"the page could not be opened in a browser: {first_line(exc)}") from exc


@contextmanager
def start(playwright: Playwright, program: str) -> Iterator[Browser]:
    from playwright.sync_api import Error

    problem = ""
    for choice in choices(program):
        for sealed in (True, False):    # some systems do not let Chromium seal itself off
            try:
                browser = playwright.chromium.launch(chromium_sandbox=sealed, **choice)
            except Error as exc:
                problem = problem or why_not(str(exc))
                continue
            try:
                yield browser
            finally:
                browser.close()
            return
    raise ScannerMissing(f"no browser could be started. {problem}")


def try_start() -> None:
    """Raises an error that says why when no browser starts."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright, start(playwright, ""):
        pass


def why_not(error: str) -> str:
    """The first line of the error never names a missing library. That is further down, in the browser's own words."""
    if missing := LIBRARY.search(error):
        return (
            f"It needs {Path(missing[1]).name}, which is not on this computer. Install Chromium with your package "
            "manager, such as `sudo pacman -S chromium` or `sudo apt install chromium`, which brings it along."
        )
    return f"Run `paraxyte setup browser`. The reason was: {first_line(error)}"


def choices(program: str) -> list[dict[str, Any]]:
    """The browser named in the settings, or else the downloaded one, Chrome, Edge, or Chromium."""
    if program:
        return [{"executable_path": program}]
    found = [path for name in INSTALLED if (path := shutil.which(name))]
    return [{}, {"channel": "chrome"}, {"channel": "msedge"}, *({"executable_path": path} for path in found)]


def view(browser: Browser, url: str, size: ScreenSize, timeout: int) -> PageView:
    phone = size.name == "phone"
    context = browser.new_context(
        viewport={"width": size.width, "height": size.height}, is_mobile=phone, has_touch=phone,
        ignore_https_errors=True, service_workers="block",      # certificates are the encryption probe's job
    )
    context.set_default_timeout(timeout * 1000)
    page, errors = context.new_page(), []
    page.on("pageerror", lambda error: errors.append(first_line(error)))
    page.goto(url, wait_until="load")
    settle(page)
    facts = page.evaluate((FOLDER / "measure.js").read_text(encoding="utf-8"))
    broken_rules = accessibility(page)
    context.close()
    return PageView(size=size, broken_rules=broken_rules, errors=errors, **facts)


def settle(page: Page) -> None:
    from playwright.sync_api import TimeoutError as TooSlow

    try:
        page.wait_for_load_state("networkidle", timeout=SETTLE)
    except TooSlow:
        pass        # some pages never stop loading, and what is there by now is what people see


def accessibility(page: Page) -> list[dict[str, Any]]:
    """Runs axe-core, a well-known accessibility checker, inside the page."""
    page.evaluate((FOLDER / "axe.min.js").read_text(encoding="utf-8"))
    run = "tags => axe.run({runOnly: tags, resultTypes: ['violations']}).then(result => result.violations)"
    return page.evaluate(run, LEVELS)


def first_line(error: Exception | str) -> str:
    return (str(error).strip() or type(error).__name__).splitlines()[0][:200]
