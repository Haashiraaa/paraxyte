"""Which programming languages a project is written in, told by the names of its files."""
from __future__ import annotations

import os
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from paraxyte.schemas import SKIPPED_FOLDERS

# HTML, CSS, SQL and settings files are left out: they are not programs of their own
ENDINGS = {
    "Python": (".py", ".pyw", ".pyi", ".ipynb"),
    "JavaScript": (".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"),
    "TypeScript": (".ts", ".tsx", ".mts", ".cts"),
    "Java": (".java",),
    "Kotlin": (".kt", ".kts"),
    "Scala": (".scala",),
    "C": (".c", ".h"),
    "C++": (".cpp", ".cc", ".cxx", ".hpp", ".hh"),
    "C#": (".cs",),
    "Go": (".go",),
    "Rust": (".rs",),
    "PHP": (".php",),
    "Ruby": (".rb",),
    "Swift": (".swift",),
    "Dart": (".dart",),
    "Elixir": (".ex", ".exs"),
    "Lua": (".lua",),
    "Perl": (".pl", ".pm"),
    "R": (".r",),
    "Shell": (".sh", ".bash", ".zsh"),
    "PowerShell": (".ps1", ".psm1"),
}
LANGUAGE_OF = {ending: language for language, endings in ENDINGS.items() for ending in endings}
PACKED = (".min.js", ".bundle.js")      # made by a program from other files, and nobody fixes them by hand


def language_of(name: str) -> str:
    """Empty for anything that is not a program."""
    return "" if name.lower().endswith(PACKED) else LANGUAGE_OF.get(Path(name).suffix.lower(), "")


def files_in(root: Path, *languages: str) -> Iterator[Path]:
    """The project's own files in these languages, or in any when none is named. Handy for a scanner of your own."""
    for folder, folders, names in os.walk(root):
        folders[:] = sorted(name for name in folders if name not in SKIPPED_FOLDERS)
        for name in sorted(names):
            language = language_of(name)
            path = Path(folder) / name
            if language and (not languages or language in languages) and not path.is_symlink():
                yield path


def count_languages(root: Path) -> dict[str, int]:
    """How many files there are in each language, the most used first."""
    return dict(Counter(language_of(path.name) for path in files_in(root)).most_common())
