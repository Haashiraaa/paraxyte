from __future__ import annotations

import json
from pathlib import Path

import pytest

from paraxyte.connector import desktop, wsl
from paraxyte.exceptions.errors import SettingsError
from paraxyte.scripts.setup import claude


def test_keeps_other_connectors(tmp_path: Path):
    path = tmp_path / desktop.FILE
    path.write_text('{"theme": "dark", "mcpServers": {"files": {"command": "npx"}}}')
    desktop.connect(tmp_path, desktop.COMMAND)
    config = json.loads(path.read_text())
    assert config["theme"] == "dark"
    assert config["mcpServers"]["files"] == {"command": "npx"}
    assert config["mcpServers"]["paraxyte"]["args"] == ["-P", "-m", "paraxyte.connector.server"]


@pytest.mark.parametrize("text", ["{oops", "[]", '{"mcpServers": []}'])
def test_a_broken_file_is_left_alone(tmp_path: Path, text: str):
    path = tmp_path / desktop.FILE
    path.write_text(text)
    with pytest.raises(SettingsError, match="left alone"):
        desktop.connect(tmp_path, desktop.COMMAND)
    assert path.read_text() == text


def test_windows_can_have_two_folders(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    usual = tmp_path / "Roaming" / "Claude"
    private = tmp_path / "Local" / "Packages" / "Claude_abc" / "LocalCache" / "Roaming" / "Claude"
    for folder in (usual, private):
        folder.mkdir(parents=True)
    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert desktop.app_folders() == [usual, private]


@pytest.mark.parametrize("platform", ["darwin", "linux"])
def test_setup_claude(tmp_path: Path, monkeypatch, capsys, platform: str):
    monkeypatch.setattr("sys.platform", platform)
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert claude.main([]) == 0
    assert "not found" in capsys.readouterr().out
    place = {"darwin": "Library/Application Support/Claude", "linux": ".config/Claude"}[platform]
    (tmp_path / place).mkdir(parents=True)
    claude.main([])
    shown = capsys.readouterr().out
    assert "Quit Claude completely" in shown and "claude mcp add" in shown
    assert (tmp_path / place / desktop.FILE).exists()


@pytest.mark.skipif("sys.platform == 'win32'", reason="WSL is a Linux")
def test_in_wsl_the_app_of_windows_is_found(tmp_path: Path, monkeypatch, capsys):
    """cmd.exe and wslpath are played by two small scripts, because no test runs in WSL."""
    programs, users = tmp_path / "bin", tmp_path / "c" / "José B"
    programs.mkdir()
    cmd = 'case "$3" in *LOCAL*) d=Local;; *) d=Roaming;; esac; printf \'C:\\\\José B\\\\%s\\r\\n\' $d | iconv -t UTF-16LE'
    wslpath = f"echo '{tmp_path}/c'$(printf '%s' \"$2\" | cut -c3- | tr '\\\\' /)"
    for name, body in {"cmd.exe": cmd, "wslpath": wslpath, "tasklist.exe": f"cat '{tmp_path}/open'"}.items():
        (programs / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (programs / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{programs}:/usr/bin:/bin")
    monkeypatch.setenv("WSL_DISTRO_NAME", "archlinux")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    claude.main([])
    assert "in WSL or on Windows" in capsys.readouterr().out
    folders = [users / "Roaming" / "Claude", users / "Local" / "Packages" / "Claude_abc" / "LocalCache" / "Roaming" / "Claude"]
    for folder in folders:
        folder.mkdir(parents=True)
    claude.main([])
    assert "Quit Claude completely" in capsys.readouterr().out
    (tmp_path / "open").write_text("Claude.exe    4312 Console    1    210,000 K")
    claude.main([])
    assert "still open and can undo this" in capsys.readouterr().out
    for folder in folders:
        entry = json.loads((folder / desktop.FILE).read_text())["mcpServers"]["paraxyte"]
        assert entry["command"] == "wsl.exe"
        assert entry["args"] == ["--distribution", "archlinux", "--cd", "~", "--exec", *desktop.COMMAND]


def test_wsl_without_windows_programs(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(wsl, "SYSTEM", "/does/not/exist")
    assert wsl.windows_folder("APPDATA") is None
    assert not wsl.runs_on_windows("claude.exe")
