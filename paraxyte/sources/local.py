"""A folder on this computer."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import Project
from paraxyte.sources.base import Source


class Local(Source):
    name = "local"

    @contextmanager
    def fetch(self, target: str) -> Iterator[Project]:
        root = Path(target).expanduser().resolve()
        if not root.is_dir():
            raise SourceError(f"{root} is not a folder. Give the path of the project to check.")
        yield Project(name=root.name or str(root), root=root)
