"""The `paraxyte` command.

A file in scripts/<group>/ is the command `paraxyte <group> <file>`. `check` is the one exception: it sits
straight in scripts/, because it is what people type most."""
from __future__ import annotations

import ast
import importlib
import sys
from pathlib import Path

from paraxyte.exceptions.errors import ParaxyteError

FOLDER = Path(__file__).parent


def scripts(folder: Path) -> dict[str, Path]:
    """The commands in a folder. Names starting with `_` are helpers."""
    files = sorted(folder.glob("[!_]*.py"))
    return {file.stem.replace("_", "-"): file for file in files if file != Path(__file__)}


def groups() -> dict[str, Path]:
    return {path.name: path for path in sorted(FOLDER.iterdir()) if path.is_dir() and scripts(path)}


def summary(script: Path) -> str:
    doc = ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or ""
    return " ".join(doc.split("\n\n")[0].split())


def listing(prefix: str, folder: Path) -> str:
    commands = scripts(folder).items()
    return "\n".join(f"  {f'{prefix} {name}':<24}{summary(path)}" for name, path in commands)


def overview() -> str:
    parts = [listing("paraxyte", FOLDER)]
    parts += [listing(f"paraxyte {name}", folder) for name, folder in groups().items()]
    return "Commands:\n" + "\n".join(parts)


def find(args: list[str]) -> tuple[Path, list[str]] | None:
    """The script these words name, and what is left for it."""
    if args and args[0] in scripts(FOLDER):
        return scripts(FOLDER)[args[0]], args[1:]
    if len(args) > 1 and args[0] in groups():
        found = scripts(groups()[args[0]]).get(args[1])
        return (found, args[2:]) if found else None
    return None


def module_name(script: Path) -> str:
    return ".".join(("paraxyte", "scripts", *script.relative_to(FOLDER).with_suffix("").parts))


def main() -> int:
    found = find(sys.argv[1:])
    if not found:
        print(overview())
        return 0 if len(sys.argv) == 1 or sys.argv[1] in ("-h", "--help") else 2
    script, rest = found
    try:
        return importlib.import_module(module_name(script)).main(rest)
    except ParaxyteError as exc:
        print(f"paraxyte: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
