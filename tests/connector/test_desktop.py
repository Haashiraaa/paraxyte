from __future__ import annotations

import json
from pathlib import Path

import pytest

from paraxyte.connector import desktop
from paraxyte.exceptions.errors import SettingsError
from paraxyte.scripts.setup import claude


def test_keeps_other_connectors(tmp_path: Path):
    path = tmp_path / desktop.FILE
    path.write_text('{"theme": "dark", "mcpServers": {"files": {"command": "npx"}}}')
    desktop.connect(tmp_path)
    config = json.loads(path.read_text())
    assert config["theme"] == "dark"
    assert config["mcpServers"]["files"] == {"command": "npx"}
    assert config["mcpServers"]["paraxyte"]["args"] == ["-P", "-m", "paraxyte.connector.server"]


@pytest.mark.parametrize("text", ["{oops", "[]", '{"mcpServers": []}'])
def test_a_broken_file_is_left_alone(tmp_path: Path, text: str):
    path = tmp_path / desktop.FILE
    path.write_text(text)
    with pytest.raises(SettingsError, match="left alone"):
        desktop.connect(tmp_path)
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
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert claude.main([]) == 0
    assert "not found" in capsys.readouterr().out
    place = {"darwin": "Library/Application Support/Claude", "linux": ".config/Claude"}[platform]
    (tmp_path / place).mkdir(parents=True)
    claude.main([])
    shown = capsys.readouterr().out
    assert "Quit Claude completely" in shown and "claude mcp add" in shown
    assert (tmp_path / place / desktop.FILE).exists()
