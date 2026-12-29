"""Scanners that people wrote for themselves, in `plugins/` in Paraxyte's home folder.

They run as part of Paraxyte, so they are only ever loaded from there, and never from the project being checked."""
from __future__ import annotations

import importlib.util
import sys
from functools import lru_cache
from pathlib import Path

from paraxyte.config.settings import home
from paraxyte.exceptions.errors import PluginDefinitionError
from paraxyte.scanners.base import Scanner

PREFIX = "paraxyte_own_"


def folder() -> Path:
    return home() / "plugins"


def own_scanners() -> list[str]:
    """Loads them, and gives their names."""
    modules = {load(path) for path in sorted(folder().glob("*.py"))}
    return [name for name, scanner in Scanner.registry.items() if scanner.__module__ in modules]


@lru_cache
def load(path: Path) -> str:
    """Importing a plug-in is what registers it, so each file is loaded once."""
    name = PREFIX + path.stem
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise PluginDefinitionError(f"your plug-in {path} cannot be read.")
    module = sys.modules[name] = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise PluginDefinitionError(
            f"your plug-in {path} does not work: {type(exc).__name__}: {exc}. Fix it, or take it out of that folder."
        ) from exc
    return name
