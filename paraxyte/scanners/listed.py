"""The packages a project names in pyproject.toml, for projects without a lock file."""
from __future__ import annotations

import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

OTHER_LISTS = ("setup.py", "setup.cfg", "Pipfile", "environment.yml")


def listed_packages(root: Path) -> list[str] | None:
    """None when they cannot be known. That is not the same as a project that needs no packages."""
    path = root / "pyproject.toml"
    if not path.is_file():
        return None
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return None
    return None if named_elsewhere(config, root) else [*lines(config)]


def named_elsewhere(config: dict[str, Any], root: Path) -> bool:
    project = config.get("project", {})
    poetry = config.get("tool", {}).get("poetry", {})
    old_style = "dependencies" not in project and any((root / name).is_file() for name in OTHER_LISTS)
    return not project or "dependencies" in project.get("dynamic", []) or "dependencies" in poetry or old_style


def lines(config: dict[str, Any]) -> Iterable[str]:
    project = config["project"]
    yield from project.get("dependencies", [])
    for table in (project.get("optional-dependencies", {}), config.get("dependency-groups", {})):
        for group in table.values():
            yield from (line for line in group if isinstance(line, str))
