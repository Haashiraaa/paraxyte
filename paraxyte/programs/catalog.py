"""Reads downloads.toml: which version of each program to use, and where it comes from."""
from __future__ import annotations

import platform
import sys
import tomllib
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

from paraxyte.exceptions.errors import DownloadFailed

FILE = Path(__file__).parent / "downloads.toml"
SYSTEMS = {"win32": "windows", "darwin": "macos", "linux": "linux"}
MACHINES = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}


class Download(BaseModel):
    file: str
    size: int
    sha256: str


class Program(BaseModel):
    version: str
    url: str
    files: dict[str, Download]


@lru_cache
def catalog() -> dict[str, Program]:
    rows = tomllib.loads(FILE.read_text(encoding="utf-8"))
    return {name: Program(**row) for name, row in rows.items()}


def this_computer() -> str:
    system = SYSTEMS.get(sys.platform, sys.platform)
    return f"{system}-{MACHINES.get(platform.machine().lower(), platform.machine())}"


def download_for(name: str) -> Download:
    found = catalog()[name].files.get(this_computer())
    if not found:
        raise DownloadFailed(f"there is no {name} for this computer ({this_computer()}).")
    return found
