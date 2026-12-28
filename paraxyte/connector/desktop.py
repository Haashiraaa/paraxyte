"""Adds Paraxyte to the settings of the Claude desktop app."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from haashi.utility import FileHandler
from haashi.utility.exceptions import UtilityError

from paraxyte.exceptions.errors import SettingsError

FILE = "claude_desktop_config.json"
# -P: Claude can start it inside a project, whose files must not be imported in place of ours
COMMAND = [sys.executable, "-P", "-m", "paraxyte.connector.server"]


def app_folders() -> list[Path]:
    """Every folder where the app may keep its settings on this computer.

    On Windows there can be two: newer versions of the app read a private copy, not the usual folder."""
    if sys.platform == "win32":
        packages = Path(os.environ["LOCALAPPDATA"]) / "Packages"
        private = packages.glob("Claude_*/LocalCache/Roaming/Claude")
        places = [Path(os.environ["APPDATA"]) / "Claude", *private]
    elif sys.platform == "darwin":
        places = [Path.home() / "Library" / "Application Support" / "Claude"]
    else:
        places = [Path.home() / ".config" / "Claude"]
    return [place for place in places if place.is_dir()]


def connect(folder: Path) -> Path:
    """Sets Paraxyte's own entry and keeps everything else in the file."""
    path = folder / FILE
    config = read(path)
    servers = config.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise SettingsError(f"`mcpServers` in {path} is not a list of connectors, so it was left alone.")
    servers["paraxyte"] = {"command": COMMAND[0], "args": COMMAND[1:]}
    FileHandler().save_json(config, path, indent=2)
    return path


def read(path: Path) -> dict:
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return {}
    try:
        config = FileHandler().read_json(path)
    except UtilityError as exc:
        raise SettingsError(f"{path} has a mistake in it, so it was left alone. Fix it first.") from exc
    if not isinstance(config, dict):
        raise SettingsError(f"{path} does not hold settings, so it was left alone.")
    return config
