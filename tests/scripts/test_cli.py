from __future__ import annotations

from pathlib import Path

import pytest

from paraxyte.schemas import Project
from paraxyte.scripts import cli


def run(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.setattr("sys.argv", ["paraxyte", *args])
    return cli.main()


def test_without_words_it_lists_the_commands(monkeypatch, capsys):
    assert run(monkeypatch) == 0
    shown = capsys.readouterr().out
    assert "paraxyte check " in shown and "paraxyte setup tools" in shown


@pytest.mark.parametrize("words", [("nope",), ("setup",), ("setup", "nope")])
def test_unknown_command(monkeypatch, words: tuple[str, ...]):
    assert run(monkeypatch, *words) == 2


def test_check_saves_a_report(monkeypatch, capsys, practice: Project, own_home: Path):
    monkeypatch.setenv("PARAXYTE_SCANNERS", '[{"name": "ruff"}, {"name": "bandit"}]')
    assert run(monkeypatch, "check", str(practice.root), "--no-open") == 0
    assert "Not ready to go live" in capsys.readouterr().out
    assert len(list((own_home / "reports").iterdir())) == 1


def test_a_wrong_folder_is_explained(monkeypatch, capsys):
    assert run(monkeypatch, "check", "/nowhere") == 2
    assert "is not a folder" in capsys.readouterr().err


def test_setup_tools(monkeypatch, capsys):
    monkeypatch.setattr("shutil.which", lambda _: None)
    assert run(monkeypatch, "setup", "tools") == 0
    assert "missing, get it from https://" in capsys.readouterr().out
