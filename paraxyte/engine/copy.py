"""Makes copies of a project to try changes on. The project itself is never touched."""
from __future__ import annotations

import shutil
from collections.abc import Sequence
from pathlib import Path

from paraxyte.exceptions.errors import ChangeRefused
from paraxyte.schemas import SKIPPED_FOLDERS, Change


def copy_project(root: Path, target: Path) -> Path:
    """Without links, installed packages and `.env` files, so no secret from one reaches a test."""

    def left_out(folder: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIPPED_FOLDERS or unwanted(Path(folder) / name)}

    shutil.copytree(root, target, ignore=left_out)
    return target.resolve()


def unwanted(path: Path) -> bool:
    secret = path.name.startswith(".env") and not path.name.endswith((".example", ".sample"))
    return path.is_symlink() or secret


def apply(changes: Sequence[Change], root: Path) -> None:
    if not changes:
        raise ChangeRefused("give at least one change.")
    for change in changes:
        apply_one(change, root)


def apply_one(change: Change, root: Path) -> None:
    path = (root / change.file).resolve()
    if not path.is_relative_to(root):
        raise ChangeRefused(f"{change.file} is outside the project.")
    if not path.is_file():
        raise ChangeRefused(f"{change.file} is not in the project, or is left out of copies.")
    text = path.read_bytes().decode("utf-8", errors="surrogateescape")
    old, new = (match_newlines(part, text) for part in (change.old, change.new))
    if not old or text.count(old) != 1:
        found = text.count(old) if old else 0
        raise ChangeRefused(f"the old text must be in {change.file} exactly once, not {found} times.")
    path.write_bytes(text.replace(old, new).encode("utf-8", errors="surrogateescape"))


def match_newlines(part: str, text: str) -> str:
    """Files written on Windows end their lines with two characters."""
    plain = part.replace("\r\n", "\n")
    return plain.replace("\n", "\r\n") if "\r\n" in text else plain
