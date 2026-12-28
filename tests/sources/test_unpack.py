from __future__ import annotations

import io
import tarfile
from pathlib import Path

import pytest

from paraxyte.exceptions.errors import SourceError
from paraxyte.sources import unpack as module
from paraxyte.sources.unpack import unpack


def tar(*members: tarfile.TarInfo) -> io.BytesIO:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for member in members:
            archive.addfile(member, io.BytesIO(b"x" * member.size))
    buffer.seek(0)
    return buffer


def member(name: str, kind: bytes = tarfile.REGTYPE, link: str = "") -> tarfile.TarInfo:
    info = tarfile.TarInfo(name)
    info.type, info.linkname = kind, link
    info.size = 1 if kind == tarfile.REGTYPE else 0
    return info


def test_drops_the_top_folder_and_every_link(tmp_path: Path):
    links = [member("top/a", tarfile.SYMTYPE, "/etc/passwd"), member("top/b", tarfile.LNKTYPE, "top/app.py")]
    unpack(tar(member("top/app.py"), *links), tmp_path)
    assert [path.name for path in tmp_path.iterdir()] == ["app.py"]


def test_nothing_is_written_outside_the_folder(tmp_path: Path):
    folder = tmp_path / "project"
    folder.mkdir()
    with pytest.raises(SourceError, match="could not be unpacked"):
        unpack(tar(member("top/../../evil.py")), folder)
    assert not (tmp_path / "evil.py").exists()


@pytest.mark.parametrize("limit", ["MAX_SIZE", "MAX_FILES"])
def test_a_huge_archive_stops(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, limit: str):
    monkeypatch.setattr(module, limit, 1)
    with pytest.raises(SourceError, match="too big"):
        unpack(tar(member("top/a.py"), member("top/b.py")), tmp_path)


def test_a_broken_download(tmp_path: Path):
    with pytest.raises(SourceError, match="could not be unpacked"):
        unpack(io.BytesIO(b"not an archive"), tmp_path)
