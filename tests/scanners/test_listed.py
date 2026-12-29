"""Projects without a lock file. What OSV-Scanner answers is copied from real runs."""
from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.scanners import newest as newest_versions
from paraxyte.scanners import osv
from paraxyte.scanners.base import Scanner
from paraxyte.scanners.listed import listed_packages
from paraxyte.schemas import Finding, Note, Project

TOOLS_ONLY = """
[project]
name = "haashi"
[project.optional-dependencies]
dev = ["pytest==9.1.1"]
[dependency-groups]
docs = [{include-group = "dev"}, "sphinx"]
"""


@pytest.mark.parametrize(("text", "expected"), [
    (TOOLS_ONLY, ["pytest==9.1.1", "sphinx"]),
    ('[project]\nname = "a"\n', []),
    ('[project]\ndynamic = ["dependencies"]\n', None),
    ('[tool.poetry.dependencies]\nflask = "*"\n', None),
    ('[tool.ruff]\nline-length = 100\n', None),
    ("not toml", None),
])
def test_what_pyproject_names(tmp_path: Path, text: str, expected: list[str] | None):
    (tmp_path / "pyproject.toml").write_text(text)
    assert listed_packages(tmp_path) == expected


def test_packages_in_setup_py_are_not_known(tmp_path: Path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "a"\n')
    (tmp_path / "setup.py").touch()
    assert listed_packages(tmp_path) is None


def row(name: str, version: str, *vulnerabilities: dict[str, Any]) -> dict[str, Any]:
    package = {"name": name, "version": version, "ecosystem": "PyPI"}
    return {"package": package, "vulnerabilities": list(vulnerabilities), "groups": [{"ids": ["GHSA-1"]}]}


def scan(root: Path, monkeypatch: pytest.MonkeyPatch, first: list[Any], newest: list[Any]) -> list[Finding]:
    """`first` is found in the project's requirements.txt, and `newest` in the list Paraxyte makes."""
    def run(command: Sequence[str], cwd: Path, *_: Any, **__: Any) -> dict[str, Any]:
        rows = newest if "-L" in command else first
        return {"results": [{"source": {"path": str(cwd / "requirements.txt")}, "packages": rows}] if rows else None}

    monkeypatch.setattr(Scanner, "find_program", lambda _: "program")
    monkeypatch.setattr(osv, "run_json", run)
    monkeypatch.setattr(newest_versions, "versions_of", lambda _: [])       # as without internet
    return [found for found in osv.Osv().scan(Project("shop", root), 9) if isinstance(found, Finding)]


def notes(root: Path, monkeypatch: pytest.MonkeyPatch, first: list[Any], newest: list[Any]) -> list[str]:
    scan(root, monkeypatch, first, newest)
    return [note.text for note in osv.Osv().scan(Project("shop", root), 9) if isinstance(note, Note)]


def test_packages_in_pyproject_are_looked_up(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "pyproject.toml").write_text('[project]\ndependencies = ["idna==3.6"]\n')
    found = scan(tmp_path, monkeypatch, [], [row("idna", "3.6", {})])
    assert [(f.topic, f.file) for f in found] == [("package:idna", "pyproject.toml")]


def test_a_project_that_needs_no_packages_is_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "a"\n')
    assert scan(tmp_path, monkeypatch, [], []) == []


def test_no_list_is_not_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with pytest.raises(ScanFailed, match="no list of packages"):
        scan(tmp_path, monkeypatch, [], [])


def test_a_package_without_a_version_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    found = scan(tmp_path, monkeypatch, [row("flask", ""), row("idna", "3.6", {})], [row("flask", "")])
    assert [(f.topic, f.file) for f in found] == [
        ("package:idna", "requirements.txt"), ("unchecked-package", "requirements.txt")
    ]
    assert "flask" in found[1].title


def test_the_newest_version_is_looked_up_when_none_is_given(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    assert scan(tmp_path, monkeypatch, [row("flask", "")], [row("flask", "3.1.3")]) == []


def test_a_package_that_is_missing_from_the_answer_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "pyproject.toml").write_text('[project]\ndependencies = ["flask", "mine @ https://a.example/mine.whl"]\n')
    found = scan(tmp_path, monkeypatch, [], [row("flask", "3.1.3")])
    assert [f.title for f in found] == ["Not checked for known security holes: mine"]


def test_the_versions_chosen_for_ranges_are_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Both the one OSV-Scanner chose and the one Paraxyte chose, but not exact ones or what they bring along."""
    (tmp_path / "requirements.txt").write_text("requests>=2\nmcp>=2.4,<3\nidna==3.6\n")
    first = [row("requests", "2.34.2"), row("mcp", ""), row("idna", "3.6"), row("certifi", "2026.1")]
    said = notes(tmp_path, monkeypatch, first, [row("mcp", "2.4.1"), row("anyio", "4.0")])
    assert len(said) == 1
    assert "requirements.txt allows a range" in said[0] and ": mcp 2.4.1, requests 2.34.2." in said[0]


def test_a_version_chosen_twice_is_named_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "requirements.txt").write_text("mcp>=2.4,<3\n")
    said = notes(tmp_path, monkeypatch, [row("mcp", ""), row("mcp", "2.4.1")], [row("mcp", "2.4.1")])
    assert said[0].count("mcp 2.4.1") == 1


def test_exact_versions_need_no_note(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    (tmp_path / "pyproject.toml").write_text('[project]\ndependencies = ["idna==3.6"]\n')
    assert notes(tmp_path, monkeypatch, [], [row("idna", "3.6")]) == []


@pytest.mark.parametrize(("line", "expected"), [
    ("flask", "flask>=0"), ("uvicorn[standard]", "uvicorn[standard]>=0"), ("flask<3", "flask<3"),
])
def test_a_name_alone_gets_a_lower_limit(line: str, expected: str):
    assert osv.any_version(line) == expected
