"""Chooses where a project's tests run when a fix is tried: in Docker, or on this computer.

    paraxyte setup sandbox              says which one is used now
    paraxyte setup sandbox computer     no Docker needed, but not sealed
    paraxyte setup sandbox docker       the default
"""
from __future__ import annotations

import argparse

import paraxyte.sandboxes  # noqa: F401  (registers the choices)
from paraxyte.config.config_file import choose_sandbox
from paraxyte.config.settings import get_settings
from paraxyte.sandboxes.base import Sandbox

ABOUT = {
    "docker": "Tests run in Docker: no internet, none of your files or keys.",
    "computer": (
        "Tests run on this computer, in a temporary copy of the project. No Docker is needed, but the tests "
        "can reach your files and the internet.\nOnly try fixes on projects you trust, such as your own."
    ),
}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup sandbox", description="Chooses where tests run.")
    parser.add_argument("name", nargs="?", choices=Sandbox.names(), help="which one to use")
    name = parser.parse_args(argv).name
    if name:
        print(f"Saved in {choose_sandbox(name)}\n")
    used = get_settings().sandbox.name
    print(ABOUT.get(used, f"Tests run in {used}."))
    return 0
