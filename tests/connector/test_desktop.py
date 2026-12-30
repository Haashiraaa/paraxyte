from __future__ import annotations

import json
import sys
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
    assert "Open Claude again" in shown and "claude mcp add" in shown
    assert (tmp_path / place / desktop.FILE).exists()


@pytest.fixture
def windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """The Windows programs are played by small scripts, because no test runs in WSL. Gives the app's two folders."""
    if sys.platform == "win32":
        pytest.skip("WSL is a Linux")
    programs, user = tmp_path / "bin", tmp_path / "c" / "José B"
    programs.mkdir()
    scripts = {
        "cmd.exe": 'case "$3" in *LOCAL*) d=Local;; *) d=Roaming;; esac; '
                   "printf 'C:\\\\José B\\\\%s\\r\\n' $d | iconv -t UTF-16LE",
        "wslpath": f"echo '{tmp_path}/c'$(printf '%s' \"$2\" | cut -c3- | tr '\\\\' /)",
        "tasklist.exe": f"cat '{tmp_path}/open'",
        "taskkill.exe": f"echo \"$@\" >> '{tmp_path}/stopped'",
    }
    for name, body in scripts.items():
        (programs / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (programs / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{programs}:/usr/bin:/bin")
    monkeypatch.setenv("WSL_DISTRO_NAME", "archlinux")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setattr(desktop, "sleep", lambda seconds: None)
    return [user / "Roaming" / "Claude", user / "Local" / "Packages" / "Claude_abc" / "LocalCache" / "Roaming" / "Claude"]


def test_in_wsl_the_app_of_windows_is_found(windows: list[Path], capsys: pytest.CaptureFixture[str]):
    claude.main([])
    assert "in WSL or on Windows" in capsys.readouterr().out
    for folder in windows:
        folder.mkdir(parents=True)
    claude.main([])
    assert "Open Claude again" in capsys.readouterr().out
    for folder in windows:
        entry = json.loads((folder / desktop.FILE).read_text())["mcpServers"]["paraxyte"]
        assert entry["command"] == "wsl.exe"
        assert entry["args"] == ["--distribution", "archlinux", "--cd", "~", "--exec", *desktop.COMMAND]


def test_an_open_app_is_only_closed_after_a_yes(windows: list[Path], tmp_path: Path, monkeypatch, capsys):
    windows[0].mkdir(parents=True)
    (tmp_path / "open").write_text("Claude.exe    4312 Console    1    210,000 K")
    monkeypatch.setattr(claude, "is_person", lambda: True)
    monkeypatch.setattr(claude, "ask_yes", lambda question: False)
    claude.main([])
    assert "Quit it completely" in capsys.readouterr().out
    assert not (tmp_path / "stopped").exists()
    monkeypatch.setattr(claude, "ask_yes", lambda question: "Claude Code" in question)
    claude.main([])
    assert "Open Claude again" in capsys.readouterr().out
    assert (tmp_path / "stopped").read_text() == "/f /im claude.exe\n" * 2


def test_wsl_without_windows_programs(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(wsl, "SYSTEM", "/does/not/exist")
    assert wsl.windows_folder("APPDATA") is None
    assert not wsl.runs_on_windows("claude.exe")


def test_says_when_the_app_undid_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def undo() -> None:
        (tmp_path / desktop.FILE).write_text("{}")

    monkeypatch.setattr(desktop, "connect_all", lambda: [desktop.connect(tmp_path, desktop.COMMAND)])
    monkeypatch.setattr(desktop, "close", undo)
    monkeypatch.setattr(desktop, "sleep", lambda seconds: None)
    assert not desktop.connect_closed()
