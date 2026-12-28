"""Finds the separate programs some scanners run."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from paraxyte.config.settings import home
from paraxyte.programs.catalog import catalog


def locate(name: str, configured: str = "") -> str | None:
    """The one named in the settings, else the one Paraxyte downloaded, else one on the PATH."""
    if configured:
        return shutil.which(configured)
    ours = place(name)
    return str(ours) if ours.is_file() else shutil.which(name)


def place(name: str) -> Path:
    """Where Paraxyte keeps its own copy. A new version gets a new folder."""
    file = f"{name}.exe" if sys.platform == "win32" else name
    return home() / "tools" / f"{name}-{catalog()[name].version}" / file
