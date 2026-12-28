"""Unpacks a downloaded project. The archive is not trusted."""
from __future__ import annotations

import tarfile
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import IO

from paraxyte.exceptions.errors import SourceError

MAX_SIZE = 1024 * 1024 * 1024
MAX_FILES = 100_000


def unpack(file: IO[bytes], folder: Path) -> None:
    """Without the archive's own top folder, and without links, which could point anywhere."""
    try:
        with tarfile.open(fileobj=file, mode="r:gz") as archive:
            archive.extractall(folder, members=wanted(archive), filter="data")
    except (tarfile.TarError, EOFError, OSError) as exc:
        raise SourceError(f"the download could not be unpacked ({type(exc).__name__}).") from exc


def wanted(archive: tarfile.TarFile) -> Iterator[tarfile.TarInfo]:
    size = 0
    for count, member in enumerate(archive, 1):
        size += member.size
        if size > MAX_SIZE or count > MAX_FILES:
            raise SourceError("the repository is too big to check once it is unpacked.")
        inside = PurePosixPath(member.name).parts[1:]
        if inside and (member.isfile() or member.isdir()):
            yield member.replace(name="/".join(inside), deep=False)
