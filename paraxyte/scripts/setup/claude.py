"""Connects Paraxyte to Claude, so you can ask Claude to check a project."""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys

from paraxyte.connector.desktop import COMMAND, connect_all, connect_closed, is_open, near_windows
from paraxyte.connector.wsl import distro
from paraxyte.scripts._ask import ask_yes, is_person

CODE = ["claude", "mcp", "add", "--transport", "stdio", "--scope", "user", "paraxyte", "--", *COMMAND]


def main(argv: list[str]) -> int:
    about = "Connects Paraxyte to the Claude desktop app, and shows how to connect Claude Code."
    argparse.ArgumentParser(prog="paraxyte setup claude", description=about).parse_args(argv)
    saved = connect_all()
    for path in saved:
        print(f"Added to the Claude desktop app, in {path}")
    if saved:
        print(finish())
    else:
        where = "in WSL or on Windows" if distro() else "on this computer"
        print(f"The Claude desktop app was not found {where}. If you have it, open it once and run this again.")
    print(f"\nTo use it in Claude Code, run:\n{as_typed(CODE)}")
    return 0


def finish() -> str:
    """The app only reads its settings when it starts, and can write its old ones back when it is open now."""
    ask = "Open Claude again, and ask it to check a project with Paraxyte."
    if not is_open():
        return ask
    also = " This also stops Claude Code, if you run it on Windows itself." if near_windows() else ""
    if not is_person() or not ask_yes(f"Claude is open and can undo this. May I close it?{also}"):
        return "Claude is open and can undo this. Quit it completely, and run this again before you open it."
    return ask if connect_closed() else "Claude put its old settings back. Quit it completely, and run this again."


def as_typed(command: list[str]) -> str:
    return subprocess.list2cmdline(command) if sys.platform == "win32" else shlex.join(command)
