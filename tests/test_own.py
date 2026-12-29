"""Scanners that people write for themselves."""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from paraxyte.app import check_project, find_scanners
from paraxyte.config.settings import Settings
from paraxyte.exceptions.errors import PluginDefinitionError
from paraxyte.own import load, own_scanners
from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Budget, PluginChoice
from paraxyte.scripts.setup import plugin
from paraxyte.sources.base import Source


@pytest.fixture(autouse=True)
def forget_them() -> Iterator[None]:
    before = dict(Scanner.registry)
    yield
    Scanner.registry.clear()
    Scanner.registry.update(before)
    load.cache_clear()


def test_a_new_one_works_right_away(tmp_path: Path, own_home: Path):
    assert plugin.main(["go"]) == 0
    (tmp_path / "shop").mkdir()
    (tmp_path / "shop" / "main.go").write_text("package main\n// FIXME later\n")
    (tmp_path / "shop" / "index.js").write_text("// FIXME later\n")
    settings = Settings(source=PluginChoice(name="local"))
    report = check_project(Source.get("local")(), str(tmp_path / "shop"), Budget.FREE, settings)
    assert [(issue.finding.file, issue.finding.line) for issue in report.issues] == [("main.go", 2)]
    assert [language.name for language in report.unread] == ["JavaScript"]
    assert "own-go" in report.ran and "ruff" not in report.ran
    assert report.advice


@pytest.mark.parametrize("language", sorted(plugin.LANGUAGES))
def test_every_language_can_be_started(language: str):
    plugin.main([language])
    assert own_scanners() == [f"own-{language}"]


def test_an_existing_one_is_kept(own_home: Path, capsys: pytest.CaptureFixture[str]):
    plugin.main(["go"])
    path = own_home / "plugins" / "go.py"
    path.write_text("mine = 1\n")
    plugin.main(["go"])
    assert "already have one" in capsys.readouterr().out and path.read_text() == "mine = 1\n"


def test_a_broken_one_is_named(own_home: Path):
    (own_home / "plugins").mkdir(parents=True)
    (own_home / "plugins" / "bad.py").write_text("def (")
    with pytest.raises(PluginDefinitionError, match=r"bad\.py does not work: SyntaxError"):
        own_scanners()


def test_named_scanners_are_the_only_ones():
    plugin.main(["go"])
    assert [scanner.name for scanner in find_scanners(Settings(scanners=[PluginChoice(name="ruff")]))] == ["ruff"]
