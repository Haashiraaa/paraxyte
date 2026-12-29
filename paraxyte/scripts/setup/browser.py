"""Downloads a small browser, for the design and accessibility checks of a running site."""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys

from paraxyte.browser.visit import install_command, try_start
from paraxyte.exceptions.errors import DownloadFailed

DOWNLOAD = [sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"]


def main(argv: list[str]) -> int:
    about = "Downloads a browser without a window (about 100 MB). Not needed if you have Chrome, Edge or Chromium."
    argparse.ArgumentParser(prog="paraxyte setup browser", description=about).parse_args(argv)
    if not importlib.util.find_spec("playwright"):
        raise DownloadFailed(f"first run `{install_command()}`, and then this command again.")
    if subprocess.run(DOWNLOAD).returncode:
        raise DownloadFailed("the browser could not be downloaded. The reason is shown above.")
    try_start()
    print("Done. `paraxyte check --server` now looks at the design too.")
    return 0
