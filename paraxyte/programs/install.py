"""Downloads a program, checks its fingerprint, and puts it in Paraxyte's home folder."""
from __future__ import annotations

import hashlib
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

import httpx

from paraxyte.exceptions.errors import DownloadFailed
from paraxyte.programs.catalog import Download, catalog, download_for
from paraxyte.programs.locate import place


def install(name: str) -> Path:
    """It only appears in its final place once it is complete and checked."""
    wanted, target = download_for(name), place(name)
    target.parent.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent.parent) as work:
        file = Path(work) / wanted.file
        fetch(catalog()[name].url + wanted.file, wanted, file)
        ready = Path(work) / "ready"
        ready.mkdir()
        unpack(file, ready / target.name)
        shutil.rmtree(target.parent, ignore_errors=True)
        ready.rename(target.parent)
    return target


def fetch(url: str, wanted: Download, file: Path) -> None:
    digest = hashlib.sha256()
    try:
        with httpx.stream("GET", url, follow_redirects=True, timeout=60) as answer, file.open("wb") as out:
            answer.raise_for_status()
            for chunk in answer.iter_bytes():
                digest.update(chunk)
                out.write(chunk)
                if out.tell() > wanted.size:
                    break
    except httpx.HTTPError as exc:
        raise DownloadFailed(f"{wanted.file} could not be downloaded ({type(exc).__name__}).") from exc
    if digest.hexdigest() != wanted.sha256:
        raise DownloadFailed(f"{wanted.file} is not the file it should be, so it was not installed.")


def unpack(file: Path, program: Path) -> None:
    """The file is the program itself, or an archive with the program and what it needs next to it."""
    if file.suffix == ".zip":
        with zipfile.ZipFile(file) as archive:
            archive.extractall(program.parent)
    elif file.suffix == ".gz":
        with tarfile.open(file) as archive:
            archive.extractall(program.parent, filter="data")
    else:
        file.rename(program)
    program.chmod(0o755)
