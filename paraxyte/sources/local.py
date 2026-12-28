"""A folder on this computer."""
from __future__ import annotations

from pathlib import Path

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import Project
from paraxyte.sources.base import Source


class Local(Source):
    name = "local"

    def fetch(self, target: str) -> Project:
        root = Path(target).expanduser().resolve()
        if not root.is_dir():
            raise SourceError(f"{root} is not a folder. Give the path of the project to check.")
        return Project(name=root.name or str(root), root=root)
