from __future__ import annotations

from pathlib import Path

import pytest

from paraxyte.exceptions.errors import SandboxFailed
from paraxyte.sandboxes.plan import needs
from paraxyte.sandboxes.plan import test_command as command_for

PYPROJECT = """
[project]
dependencies = ["flask>=3"]
optional-dependencies = {dev = ["httpx"], docs = ["sphinx"]}
[dependency-groups]
test = ["pytest-cov", {include-group = "other"}]
"""


def test_packages_come_from_every_usual_place(tmp_path: Path):
    (tmp_path / "requirements.txt").write_text("# web\nflask==3.0  # pinned\n-r other.txt\n-e .\n\n")
    (tmp_path / "requirements-dev.txt").write_text("respx\n")
    (tmp_path / "pyproject.toml").write_text(PYPROJECT)
    assert needs(tmp_path) == ["flask==3.0", "respx", "flask>=3", "pytest-cov", "httpx", "pytest"]


def test_a_list_it_cannot_read_is_said(tmp_path: Path):
    (tmp_path / "requirements.txt").write_text("flask==3.0 \\\n  --hash=sha256:00\n")
    with pytest.raises(SandboxFailed, match=r"requirements\.txt"):
        needs(tmp_path)


def test_how_tests_are_started(tmp_path: Path):
    (tmp_path / "manage.py").touch()
    assert command_for(tmp_path) is None
    (tmp_path / "tests.py").touch()
    assert command_for(tmp_path) == ["python", "manage.py", "test"]
    (tmp_path / "pytest.ini").touch()
    assert (command_for(tmp_path) or [])[:3] == ["python", "-m", "pytest"]
