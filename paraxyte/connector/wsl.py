"""Finds the Windows side of a computer when Paraxyte runs inside WSL."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

SYSTEM = "/mnt/c/Windows/System32"              # for when WSL leaves the Windows folders out of PATH


def distro() -> str:
    """The name of the Linux we are in, as Windows knows it. Empty outside WSL."""
    return os.environ.get("WSL_DISTRO_NAME", "")


def from_windows(command: list[str]) -> list[str]:
    """What a Windows program must run to start a command in here."""
    return ["wsl.exe", "--distribution", distro(), "--cd", "~", "--exec", *command]


def windows_folder(variable: str) -> Path | None:
    """A folder that Windows keeps in a variable, such as APPDATA, as seen from in here."""
    # /u answers in UTF-16, so that a name with an accent survives
    said = answer([program("cmd.exe"), "/u", "/c", f"echo %{variable}%"]).decode("utf-16-le", "ignore").strip()
    path = answer(["wslpath", "-u", said]).decode().strip() if ":" in said else ""
    return Path(path) if path else None


def runs_on_windows(name: str) -> bool:
    """Whether a program is open on Windows, asked from Windows itself or from WSL."""
    return name.encode() in answer([program("tasklist.exe"), "/nh", "/fi", f"imagename eq {name}"]).lower()


def stop_on_windows(name: str) -> None:
    answer([program("taskkill.exe"), "/f", "/im", name])


def program(name: str) -> str:
    return shutil.which(name) or f"{SYSTEM}/{name}"


def answer(command: list[str]) -> bytes:
    try:
        return subprocess.run(command, capture_output=True, timeout=20, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return b""                              # Windows programs can be turned off in WSL
