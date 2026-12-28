"""Downloading programs, with a stand-in for the download."""
from __future__ import annotations

import hashlib
import io
import os
import tarfile
import zipfile
from pathlib import Path

import httpx
import pytest

from paraxyte.exceptions.errors import DownloadFailed
from paraxyte.programs import catalog, install
from paraxyte.programs.catalog import Download, Program
from paraxyte.programs.locate import locate

PROGRAM = b"#!/bin/sh\necho hello\n"


def as_tar(name: str) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo(name)
        info.size = len(PROGRAM)
        archive.addfile(info, io.BytesIO(PROGRAM))
    return buffer.getvalue()


def as_zip(name: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, PROGRAM)
        archive.writestr("needed.dll", b"x")
    return buffer.getvalue()


@pytest.fixture
def offer(monkeypatch: pytest.MonkeyPatch):
    """Makes `gitleaks` a download with this content. `sent` is what really arrives."""
    monkeypatch.setattr(install.httpx, "stream", None)

    def use(file: str, content: bytes, sent: bytes | None = None, code: int = 200) -> None:
        fingerprint = hashlib.sha256(content).hexdigest()
        download = Download(file=file, size=len(content), sha256=fingerprint)
        program = Program(version="1", url="https://example.com/", files={catalog.this_computer(): download})
        catalog.catalog.cache_clear()
        real = catalog.catalog()
        monkeypatch.setitem(real, "gitleaks", program)
        transport = httpx.MockTransport(lambda _: httpx.Response(code, content=sent or content))
        client = httpx.Client(transport=transport)
        monkeypatch.setattr(install.httpx, "stream", lambda method, url, **_: client.stream(method, url))

    yield use
    catalog.catalog.cache_clear()


def program_name() -> str:
    return "gitleaks.exe" if os.name == "nt" else "gitleaks"


@pytest.mark.parametrize("kind", ["plain", "tar.gz", "zip"])
def test_installs_and_is_found(offer, own_home: Path, kind: str):
    make = {"plain": lambda _: PROGRAM, "tar.gz": as_tar, "zip": as_zip}[kind]
    offer(f"gitleaks.{kind}" if kind != "plain" else "gitleaks_x64", make(program_name()))
    path = install.install("gitleaks")
    assert path.read_bytes() == PROGRAM
    assert os.access(path, os.X_OK)
    assert locate("gitleaks") == str(path)
    assert [folder.name for folder in (own_home / "tools").iterdir()] == ["gitleaks-1"]


@pytest.mark.parametrize("sent", [b"something else", PROGRAM * 1000])
def test_a_changed_file_is_never_installed(offer, own_home: Path, sent: bytes):
    offer("gitleaks_x64", PROGRAM, sent=sent)
    with pytest.raises(DownloadFailed, match="not the file it should be"):
        install.install("gitleaks")
    assert not list((own_home / "tools").iterdir())


def test_a_failed_download_is_explained(offer):
    offer("gitleaks_x64", PROGRAM, code=404)
    with pytest.raises(DownloadFailed, match="could not be downloaded"):
        install.install("gitleaks")


def test_an_unknown_kind_of_computer(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("platform.machine", lambda: "riscv64")
    with pytest.raises(DownloadFailed, match="riscv64"):
        catalog.download_for("gitleaks")


def test_every_program_exists_for_every_common_computer():
    systems = {f"{system}-{arch}" for system in ("linux", "macos", "windows") for arch in ("x64", "arm64")}
    for program in catalog.catalog().values():
        assert program.files.keys() == systems
        assert program.version in program.url
        assert all(len(file.sha256) == 64 for file in program.files.values())


def test_the_settings_come_first(tmp_path: Path):
    mine = tmp_path / program_name()
    mine.write_bytes(PROGRAM)
    mine.chmod(0o755)
    assert locate("gitleaks", str(mine)) == str(mine)
    assert locate("gitleaks", "/nowhere/gitleaks") is None
