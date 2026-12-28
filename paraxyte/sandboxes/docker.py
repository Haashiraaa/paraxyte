"""Docker: runs the tests in a container without internet, which is thrown away afterwards."""
from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
import tarfile
import uuid
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel

from paraxyte.exceptions.errors import SandboxFailed, SandboxMissing
from paraxyte.sandboxes.base import Sandbox
from paraxyte.sandboxes.plan import needs, test_command
from paraxyte.schemas import TestRun

INSTALL_TIMEOUT = 900
NO_TESTS = 5            # what pytest answers when it finds none
LINES = 25
LIMITS = (
    "--network=none", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=1000:1000",
    "--memory=2g", "--memory-swap=2g", "--cpus=2", "--pids-limit=512",
)
RECIPE = """FROM {image}
RUN mkdir /app && chown 1000:1000 /app
WORKDIR /app
COPY needs.txt /needs.txt
RUN pip install --no-cache-dir --disable-pip-version-check -r /needs.txt
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app:/app/src
"""


class DockerSettings(BaseModel):
    image: str = "python:3.12-slim"


class Docker(Sandbox):
    name = "docker"
    settings_model = DockerSettings
    settings: DockerSettings

    def run_tests(self, root: Path, timeout: int) -> TestRun:
        command = test_command(root)
        if not command:
            return TestRun(None, "the project has no tests")
        image = self._image(needs(root))
        name = f"paraxyte-{uuid.uuid4().hex}"
        inside = ["sh", "-c", 'tar xf - && exec "$@" < /dev/null', "sh", *command]
        try:
            done = docker(["run", "--rm", "-i", f"--name={name}", *LIMITS, image, *inside], timeout, pack(root))
        except subprocess.TimeoutExpired:
            docker(["rm", "--force", name], 60)
            return TestRun(False, f"the tests took longer than {timeout} seconds")
        if done.returncode == NO_TESTS and "pytest" in command:
            return TestRun(None, "the project has no tests")
        return TestRun(done.returncode == 0, last_lines(done))

    def _image(self, packages: Sequence[str]) -> str:
        """Holds the packages and nothing of the project's code. Kept, so the next run starts at once."""
        recipe, listed = RECIPE.format(image=self.settings.image), "\n".join(packages)
        tag = f"paraxyte-tests:{hashlib.sha256((recipe + listed).encode()).hexdigest()[:16]}"
        if docker(["version"], 60).returncode:
            raise SandboxMissing("Docker is not running. Start Docker Desktop and try again.")
        if docker(["image", "inspect", tag], 60).returncode == 0:
            return tag
        files = as_tar({"Dockerfile": recipe.encode(), "needs.txt": listed.encode()})
        try:
            built = docker(["build", "--progress=plain", "--tag", tag, "-"], INSTALL_TIMEOUT, files)
        except subprocess.TimeoutExpired:
            raise SandboxFailed("installing the project's packages took too long.") from None
        if built.returncode:
            raise SandboxFailed(f"the project's packages could not be installed:\n{last_lines(built)}")
        return tag


def docker(args: Sequence[str], timeout: int, data: bytes = b"") -> subprocess.CompletedProcess[bytes]:
    program = shutil.which("docker")
    if not program:
        raise SandboxMissing("Docker is not installed. Get it from https://docs.docker.com/get-docker/")
    return subprocess.run([program, *args], input=data, capture_output=True, timeout=timeout, check=False)


def as_tar(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(content), 0o644
            archive.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def pack(root: Path) -> bytes:
    paths = sorted(path for path in root.rglob("*") if path.is_file() and not path.is_symlink())
    return as_tar({path.relative_to(root).as_posix(): path.read_bytes() for path in paths})


def last_lines(done: subprocess.CompletedProcess[bytes]) -> str:
    text = (done.stdout + b"\n" + done.stderr).decode("utf-8", errors="replace").strip()
    return "\n".join(text.splitlines()[-LINES:])[-3000:]
