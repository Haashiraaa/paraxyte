"""Shows which scanners are ready, and downloads the missing ones."""
from __future__ import annotations

import argparse
import sys

import paraxyte.scanners  # noqa: F401  (registers the scanners)
from paraxyte.config.settings import get_settings
from paraxyte.programs.catalog import catalog, download_for
from paraxyte.programs.install import install
from paraxyte.programs.locate import locate
from paraxyte.scanners.base import Scanner


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup tools", description="Gets the scanners ready.")
    parser.add_argument("--yes", action="store_true", help="download what is missing without asking")
    yes = parser.parse_args(argv).yes
    scanners = [Scanner.from_choice(choice) for choice in get_settings().scanners]
    missing = [scanner.program for scanner in scanners if not is_ready(scanner)]
    for scanner in scanners:
        print(f"{scanner.name:<10}{'ready' if is_ready(scanner) else 'missing':<10}{scanner.checks}")
    if missing and (yes or agreed(missing)):
        get_all(missing)
    return 0


def is_ready(scanner: Scanner) -> bool:
    return not scanner.program or bool(locate(scanner.program, scanner.settings.program))


def agreed(missing: list[str]) -> bool:
    size = sum(download_for(name).size for name in missing) // 1_000_000
    question = f"\nDownload {', '.join(missing)} from GitHub? It is {size} MB. [y/N] "
    if not sys.stdin.isatty():
        print("\nRun `paraxyte setup tools --yes` to download what is missing.")
        return False
    return input(question).strip().lower() in ("y", "yes")


def get_all(missing: list[str]) -> None:
    for name in missing:
        print(f"Downloading {name} {catalog()[name].version}...")
        print(f"  saved as {install(name)}")
    print("Done. Every scanner is ready.")
