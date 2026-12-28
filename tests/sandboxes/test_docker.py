"""Uses the real Docker. Its first run downloads packages, so it needs the internet."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from paraxyte.exceptions.errors import SandboxFailed, SandboxMissing
from paraxyte.sandboxes import docker
from paraxyte.sandboxes.docker import Docker, DockerSettings

IMAGE = os.environ.get("PARAXYTE_TEST_IMAGE", DockerSettings().image)
SEALED = """
import os, socket, pytest

def test_sealed():
    with pytest.raises(OSError):
        socket.create_connection(("1.1.1.1", 443), 3)
    assert os.getuid() == 1000
    assert not any("SECRET" in name for name in os.environ)
    open("made.txt", "w").close()
"""


def runs_linux() -> bool:
    try:
        return docker.docker(["info", "--format", "{{.OSType}}"], 60).stdout.strip() == b"linux"
    except (SandboxMissing, subprocess.TimeoutExpired):
        return False


needs_docker = pytest.mark.skipif(not runs_linux(), reason="Docker with Linux containers is not running")


@pytest.fixture
def sandbox() -> Docker:
    return Docker(DockerSettings(image=IMAGE))


def project(root: Path, test: str) -> Path:
    (root / "test_app.py").write_text(test)
    return root


@needs_docker
def test_the_project_is_sealed_off(tmp_path: Path, sandbox: Docker, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MY_SECRET", "x")
    result = sandbox.run_tests(project(tmp_path, SEALED), 60)
    assert result.passed is True, result.detail
    assert [path.name for path in tmp_path.iterdir()] == ["test_app.py"]


@needs_docker
def test_failing_tests_are_shown(tmp_path: Path, sandbox: Docker):
    result = sandbox.run_tests(project(tmp_path, "def test_no():\n    assert 1 == 2\n"), 60)
    assert result.passed is False
    assert "assert 1 == 2" in result.detail


@needs_docker
def test_endless_tests_are_stopped(tmp_path: Path, sandbox: Docker):
    result = sandbox.run_tests(project(tmp_path, "import time\ndef test_a():\n    time.sleep(99)\n"), 4)
    assert result.passed is False
    assert "longer than 4 seconds" in result.detail
    assert b"paraxyte-" not in docker.docker(["ps", "--format", "{{.Names}}"], 60).stdout


@needs_docker
def test_a_package_that_does_not_exist_is_said(tmp_path: Path, sandbox: Docker):
    (tmp_path / "requirements.txt").write_text("requests==0.0.0.1\n")
    with pytest.raises(SandboxFailed, match=r"requests==0\.0\.0\.1"):
        sandbox.run_tests(project(tmp_path, "def test_a(): pass\n"), 60)


def test_no_tests_is_not_a_pass(tmp_path: Path, sandbox: Docker):
    (tmp_path / "app.py").touch()
    assert sandbox.run_tests(tmp_path, 60).passed is None


def test_missing_docker_is_said(tmp_path: Path, sandbox: Docker, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PATH", "")
    with pytest.raises(SandboxMissing, match="not installed"):
        sandbox.run_tests(project(tmp_path, SEALED), 60)
