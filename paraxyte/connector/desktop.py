"""Adds Paraxyte to the settings of the Claude desktop app."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from time import sleep

from haashi.utility import FileHandler
from haashi.utility.exceptions import UtilityError

from paraxyte.connector.wsl import (
    answer,
    distro,
    from_windows,
    runs_on_windows,
    stop_on_windows,
    windows_folder,
)
from paraxyte.exceptions.errors import SettingsError

FILE = "claude_desktop_config.json"
# -P: Claude can start it inside a project, whose files must not be imported in place of ours
COMMAND = [sys.executable, "-P", "-m", "paraxyte.connector.server"]


def connect_all() -> list[Path]:
    """Adds Paraxyte to every copy of the app's settings, also those of Windows when we run in WSL."""
    ours = [connect(folder, COMMAND) for folder in app_folders()]
    return ours + [connect(folder, from_windows(COMMAND)) for folder in windows_app_folders()]


def is_open() -> bool:
    """While the app is open it can write its old settings back over ours. Not known on Linux itself."""
    if sys.platform == "darwin":
        return bool(answer(["pgrep", "-x", "Claude"]))
    return near_windows() and runs_on_windows("claude.exe")


def connect_closed() -> bool:
    """Closes the app, connects it, and closes it again, because it can start itself in between.

    It is stopped without a chance to save, or it would write its old settings back. False when it still did."""
    close()
    saved = connect_all()
    close()
    sleep(2)
    return all("paraxyte" in read(path).get("mcpServers", {}) for path in saved)


def close() -> None:
    if near_windows():
        stop_on_windows("claude.exe")
    else:
        answer(["pkill", "-9", "-x", "Claude"])


def near_windows() -> bool:
    return sys.platform == "win32" or bool(distro())


def app_folders() -> list[Path]:
    """Every folder where the app may keep its settings on this system."""
    if sys.platform == "win32":
        places = on_windows(Path(os.environ["APPDATA"]), Path(os.environ["LOCALAPPDATA"]))
    elif sys.platform == "darwin":
        places = [Path.home() / "Library" / "Application Support" / "Claude"]
    else:
        places = [Path.home() / ".config" / "Claude"]
    return [place for place in places if place.is_dir()]


def windows_app_folders() -> list[Path]:
    """The same on the Windows side of WSL. Empty outside WSL."""
    if not distro():
        return []
    roaming, local = windows_folder("APPDATA"), windows_folder("LOCALAPPDATA")
    return [place for place in on_windows(roaming, local) if place.is_dir()] if roaming and local else []


def on_windows(roaming: Path, local: Path) -> list[Path]:
    """There can be two: newer versions of the app read a private copy, not the usual folder."""
    return [roaming / "Claude", *(local / "Packages").glob("Claude_*/LocalCache/Roaming/Claude")]


def connect(folder: Path, command: list[str]) -> Path:
    """Sets Paraxyte's own entry and keeps everything else in the file."""
    path = folder / FILE
    config = read(path)
    servers = config.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise SettingsError(f"`mcpServers` in {path} is not a list of connectors, so it was left alone.")
    servers["paraxyte"] = {"command": command[0], "args": command[1:]}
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
