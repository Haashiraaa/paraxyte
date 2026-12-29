"""Starts a scanner of your own for a language that Paraxyte cannot read yet.

    paraxyte setup plugin go
"""
from __future__ import annotations

import argparse
from pathlib import Path

from haashi.utility import FileHandler

from paraxyte.languages import ENDINGS
from paraxyte.newer import short_name
from paraxyte.own import folder

STARTER = Path(__file__).parent / "_plugin.txt"
LANGUAGES = {short_name(language): language for language in ENDINGS}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup plugin", description="Starts a scanner of your own.")
    parser.add_argument("language", type=str.lower, choices=sorted(LANGUAGES), help="what it reads", metavar="language")
    name = parser.parse_args(argv).language
    path = folder() / f"{name}.py"
    if path.exists():
        print(f"You already have one: {path}")
        return 0
    text = STARTER.read_text(encoding="utf-8").replace("LANGUAGE", LANGUAGES[name]).replace("NAME", name)
    path.parent.mkdir(parents=True, exist_ok=True)
    FileHandler().save_txt(text, path)
    print(
        f"Made {path}\n\nIt works already, but it only finds notes such as FIXME. Open it and add what else to look for.\n"
        "Every `paraxyte check` uses it from now on. To stop that, delete the file."
    )
    return 0
