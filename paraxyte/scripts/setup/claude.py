"""Connects Paraxyte to Claude, so you can ask Claude to check a project."""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys

from paraxyte.connector.desktop import COMMAND, connect_all, is_open
from paraxyte.connector.wsl import distro

CODE = ["claude", "mcp", "add", "--transport", "stdio", "--scope", "user", "paraxyte", "--", *COMMAND]


def main(argv: list[str]) -> int:
    about = "Connects Paraxyte to the Claude desktop app, and shows how to connect Claude Code."
    argparse.ArgumentParser(prog="paraxyte setup claude", description=about).parse_args(argv)
    saved = connect_all()
    for path in saved:
        print(f"Added to the Claude desktop app, in {path}")
    if saved and is_open():
        print("Claude is still open and can undo this. Quit it with its icon near the clock, and run this again before you open it.")
    elif saved:
        print("Quit Claude completely and open it again. Then ask it to check a project with Paraxyte.")
    else:
        where = "in WSL or on Windows" if distro() else "on this computer"
        print(f"The Claude desktop app was not found {where}. If you have it, open it once and run this again.")
    print(f"\nTo use it in Claude Code, run:\n{as_typed(CODE)}")
    return 0


def as_typed(command: list[str]) -> str:
    return subprocess.list2cmdline(command) if sys.platform == "win32" else shlex.join(command)
