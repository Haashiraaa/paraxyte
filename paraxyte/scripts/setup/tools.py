"""Shows which scanners are ready, and where to get the missing ones."""
from __future__ import annotations

import shutil

import paraxyte.scanners  # noqa: F401  (registers the scanners)
from paraxyte.config.settings import get_settings
from paraxyte.scanners.base import Scanner

PROGRAMS = {"opengrep": "opengrep", "osv": "osv-scanner", "gitleaks": "gitleaks"}


def status(scanner: Scanner) -> str:
    program = PROGRAMS.get(scanner.name)
    ready = not program or shutil.which(scanner.settings.program or program)
    return "ready" if ready else f"missing, get it from {scanner.install_hint}"


def main(argv: list[str]) -> int:
    for choice in get_settings().scanners:
        scanner = Scanner.from_choice(choice)
        print(f"{scanner.name:<10} {scanner.checks:<45} {status(scanner)}")
    return 0
