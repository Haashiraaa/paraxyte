"""Tests on this computer. The packages are not downloaded here: this Python already has pytest."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

from paraxyte.exceptions.errors import SandboxFailed
from paraxyte.sandboxes import computer
from paraxyte.sandboxes.computer import Computer

KEYS = """
import os
from pathlib import Path

def test_no_keys_and_no_home():
    assert "MY_SECRET" not in os.environ
    assert list(Path.home().iterdir()) == []
"""
STARTS_ANOTHER = """
import subprocess, sys, time

def test_slow():
    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(3); open('still-here', 'w')"])
    time.sleep(60)
"""
LEAVES_ONE_RUNNING = """
import subprocess, sys

def test_quick():
    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(2); open('still-here', 'w')"])
"""


@pytest.fixture
def sandbox(monkeypatch: pytest.MonkeyPatch) -> Computer:
    monkeypatch.setattr(computer, "prepare", lambda packages, env: Path(sys.executable))
    return Computer()


def project(root: Path, test: str) -> Path:
    root.mkdir(exist_ok=True)
    (root / "test_app.py").write_text(test)
    return root


def test_no_keys_reach_the_tests(tmp_path: Path, sandbox: Computer, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MY_SECRET", "x")
    result = sandbox.run_tests(project(tmp_path / "app", KEYS), 60)
    assert result.passed is True, result.detail


def test_failing_tests_are_shown(tmp_path: Path, sandbox: Computer):
    result = sandbox.run_tests(project(tmp_path / "app", "def test_no():\n    assert 1 == 2\n"), 60)
    assert result.passed is False
    assert "assert 1 == 2" in result.detail


def test_what_the_tests_started_is_stopped_too(tmp_path: Path, sandbox: Computer):
    root = project(tmp_path / "app", STARTS_ANOTHER)
    assert "longer than 2 seconds" in sandbox.run_tests(root, 2).detail

    time.sleep(3.5)
    assert not (root / "still-here").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="Windows cannot find it once the tests are over")
def test_what_the_tests_left_running_is_stopped(tmp_path: Path, sandbox: Computer):
    root = project(tmp_path / "app", LEAVES_ONE_RUNNING)
    assert sandbox.run_tests(root, 60).passed is True

    time.sleep(2.5)
    assert not (root / "still-here").exists()


def test_no_tests_is_not_a_pass(tmp_path: Path, sandbox: Computer):
    assert sandbox.run_tests(project(tmp_path / "app", ""), 60).passed is None


def test_packages_that_cannot_be_installed_are_said(tmp_path: Path):
    with pytest.raises(SandboxFailed, match="no such thing"):
        computer.step([sys.executable, "-c", "raise SystemExit('no such thing')"], tmp_path, computer.clean_env(tmp_path, tmp_path))
