"""This computer: runs the tests in a temporary folder, for people without Docker.

It is not sealed. The tests get no keys from the terminal, but they can reach the internet and every file you
can. That is why Docker is the default, and only `paraxyte setup sandbox computer` switches to this."""
from __future__ import annotations

import hashlib
import os
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path

from paraxyte.config.settings import home
from paraxyte.exceptions.errors import SandboxFailed
from paraxyte.sandboxes.base import Sandbox, last_lines, read_tests
from paraxyte.sandboxes.plan import needs, test_command
from paraxyte.schemas import TestRun

INSTALL_TIMEOUT = 900
KEPT = (
    "PATH", "LANG", "LC_ALL", "SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR",
    "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "PIP_CERT",
)
ONE_AT_A_TIME = threading.Lock()     # two copies of an app would fight over the same port


class Computer(Sandbox):
    name = "computer"

    def run_tests(self, root: Path, timeout: int) -> TestRun:
        command = test_command(root)
        if not command:
            return TestRun(None, "the project has no tests")
        with ONE_AT_A_TIME, tempfile.TemporaryDirectory(prefix="paraxyte-home-", ignore_cleanup_errors=True) as own:
            env = clean_env(Path(own), root)
            python = prepare(needs(root), env)
            try:
                done = run([str(python), *command[1:]], root, env, timeout)
            except subprocess.TimeoutExpired:
                return TestRun(False, f"the tests took longer than {timeout} seconds")
            return read_tests(done, command)


def clean_env(own: Path, root: Path) -> dict[str, str]:
    """Without the keys that may be set in this terminal, and with an empty home folder."""
    kept = {name: value for name, value in os.environ.items() if name.upper() in KEPT}
    own_home, temporary = own / "home", own / "temporary"
    for folder in (own_home, temporary):
        folder.mkdir(exist_ok=True)
    homes = dict.fromkeys(("HOME", "USERPROFILE"), str(own_home))
    folders = homes | dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(temporary))
    paths = os.pathsep.join((str(root), str(root / "src")))
    return {**kept, **folders, "PYTHONPATH": paths, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def prepare(packages: Sequence[str], env: dict[str, str]) -> Path:
    """A Python with the project's packages. Kept, so the next run starts at once."""
    listed = "\n".join(packages)
    key = hashlib.sha256(f"{sys.version}\n{sys.base_prefix}\n{listed}".encode()).hexdigest()[:16]
    folder = home() / "tests" / key
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    ready = folder / "ready"
    if ready.exists():
        return python
    install = {name: value for name, value in env.items() if name != "PYTHONPATH"}
    step([sys.executable, "-m", "venv", "--clear", str(folder)], folder.parent, install)
    (folder / "needs.txt").write_text(listed, encoding="utf-8")
    pip = [str(python), "-m", "pip", "install", "--disable-pip-version-check", "-r", "needs.txt"]
    step(pip, folder, install)
    ready.touch()
    return python


def step(command: Sequence[str], folder: Path, env: dict[str, str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    try:
        done = run(command, folder, env, INSTALL_TIMEOUT)
    except subprocess.TimeoutExpired:
        raise SandboxFailed("installing the project's packages took too long.") from None
    if done.returncode:
        raise SandboxFailed(f"the project's packages could not be installed:\n{last_lines(done)}")


def run(
    command: Sequence[str], folder: Path, env: dict[str, str], timeout: int
) -> subprocess.CompletedProcess[bytes]:
    """Afterwards nothing the command started is left running, whether it finished or its time was up."""
    pipe = subprocess.PIPE
    with subprocess.Popen(
        command, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=pipe, stderr=pipe, start_new_session=True
    ) as process:
        try:
            out, err = process.communicate(timeout=timeout)
        finally:
            stop(process)
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def stop(process: subprocess.Popen[bytes]) -> None:
    """Windows cannot find what a command started once the command itself is gone."""
    if sys.platform == "win32":
        if process.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, check=False)
        return
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
