"""Which version a range stands for. deps.dev is replaced by a short list of versions."""
from __future__ import annotations

from pathlib import Path

import pytest
from packaging.version import Version

from paraxyte.scanners import newest
from paraxyte.scanners.newest import as_written, in_turns, pin, pin_all


@pytest.fixture(autouse=True)
def versions(monkeypatch: pytest.MonkeyPatch):
    known = {"mcp": ["1.0", "2.4.0", "2.10.1", "3.0.0", "3.1.0rc1"], "new": ["1.0b1"]}
    monkeypatch.setattr(newest, "versions_of", lambda name: [Version(text) for text in known.get(name, [])])


@pytest.mark.parametrize(("line", "expected"), [
    ("mcp>=2.4,<3", "mcp==2.10.1"),                         # 2.10 is newer than 2.4
    ("mcp", "mcp==3.0.0"),                                  # not the one made for testing
    ("mcp[cli]>=1 ; python_version > '3'", "mcp[cli]==3.0.0"),
    ("mcp==1.0", "mcp==1.0"),
    ("mcp==2.*  # why", "mcp==2.10.1"),
    ("new>=1.0b1", "new==1.0b1"),
    ("mcp>9", "mcp>9"),
    ("private>=1,<2", "private<2,>=1"),
    ("mine @ https://example.com/mine.whl", "mine @ https://example.com/mine.whl"),
])
def test_the_newest_version_that_fits(line: str, expected: str):
    assert pin(line) == expected


def test_the_same_version_is_looked_up_once():
    assert pin_all(["mcp>=2.4,<3", "mcp==2.10.1"]) == {"mcp>=2.4,<3": "mcp==2.10.1", "mcp==2.10.1": "mcp==2.10.1"}
    assert in_turns(["mcp==2.10.1", "mcp==2.10.1"]) == [["mcp==2.10.1"]]


def test_two_versions_of_one_package_are_looked_up_apart():
    assert in_turns(["mcp==1.0", "flask==3.0", "MCP==2.0"]) == [["mcp==1.0", "flask==3.0"], ["MCP==2.0"]]


def test_the_limits_in_a_list_are_kept(tmp_path: Path):
    path = tmp_path / "requirements.txt"
    path.write_text("# mine\n-r other.txt\nPydantic_Settings>=2,<3\n")
    assert as_written(path) == {"pydantic-settings": "Pydantic_Settings>=2,<3"}
    assert as_written(tmp_path / "Pipfile") == {}
