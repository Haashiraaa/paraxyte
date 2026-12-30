"""Logging in to a server. No test does: a stand-in for ssh answers, and on Linux the real script runs right here."""
from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable
from typing import Any

import pytest

from paraxyte.exceptions.errors import ServerError
from paraxyte.schemas import Machine
from paraxyte.scripts import check
from paraxyte.servers import ssh
from tests.inspectors.machines import GOOD
from tests.inspectors.machines import machine as good

Runs = list[tuple[list[str], bytes]]


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Runs]:
    """A server whose account `ada` is not root, and becomes root with the password `right`."""
    def use(code: int = 0, whole: bool = True) -> Runs:
        runs: Runs = []

        def run(line: list[str], input: bytes = b"", **_: Any) -> subprocess.CompletedProcess[bytes]:  # noqa: A002
            if "-G" in line:
                return subprocess.CompletedProcess(line, 0, b"hostname 10.0.0.5\nport 22\n", b"")
            runs.append((line, input))
            found = re.search(r"mark=(paraxyte-\w+)", line[-1])
            assert found
            root = line[-1].startswith("sudo")
            said = "\n".join(f"\n{found[1]} {name}\n{text}\n{found[1]} = 0" for name, text in {"user": "0" if root else "1000"}.items())
            refused = root and input != b"right\n"
            out = "" if refused or not whole else f"{said}\n\n{found[1]} end\n"
            return subprocess.CompletedProcess(line, code or int(refused), out.encode(), b"Warning\nPermission denied (publickey).\n")

        monkeypatch.setattr(ssh.shutil, "which", lambda name: name)
        monkeypatch.setattr(ssh.subprocess, "run", run)
        return runs

    return use


def test_a_password_goes_in_by_itself_and_never_in_the_command(server: Callable[..., Runs]):
    runs = server()
    words = iter(["wrong", "right"])
    assert ssh.open_machine("ada@shop.test", lambda _: next(words)).admin
    assert [sent for _, sent in runs] == [b"", b"wrong\n", b"right\n"]
    assert not any("right" in part or "wrong" in part for line, _ in runs for part in line)


def test_without_a_password_or_a_person_it_goes_on(server: Callable[..., Runs]):
    runs = server()
    assert not ssh.open_machine("ada@shop.test", lambda _: "").admin
    assert not ssh.open_machine("ada@shop.test").admin
    assert ["BatchMode=yes" in line for line, _ in runs] == [False, True]


def test_after_three_wrong_passwords_it_goes_on(server: Callable[..., Runs]):
    runs = server()
    assert not ssh.open_machine("ada@shop.test", lambda _: "wrong").admin
    assert len(runs) == 4


@pytest.mark.parametrize("target", ["-oProxyCommand=evil", "ada@shop.test; ls", "a b", "$(ls)", ""])
def test_only_a_server_is_accepted(target: str, server: Callable[..., Runs]):
    runs = server()
    with pytest.raises(ServerError, match="not a server"):
        ssh.open_machine(target)
    assert runs == []


def test_what_went_wrong_is_said(server: Callable[..., Runs]):
    server(code=255)
    with pytest.raises(ServerError, match=r"Permission denied \(publickey\)"):
        ssh.open_machine("ada@shop.test")
    server(whole=False)
    with pytest.raises(ServerError, match="only look at Linux"):
        ssh.open_machine("ada@shop.test")


def test_a_private_address_is_not_tried(server: Callable[..., Runs]):
    server()
    assert ssh.public_address("ada@shop.test") == ""


@pytest.mark.skipif(sys.platform != "linux", reason="the script is for Linux servers")
def test_the_script_answers_every_question():
    text = f"mark=m\n{ssh.SCRIPT.read_text(encoding='utf-8')}"
    done = subprocess.run(["sh", "-c", text], capture_output=True, timeout=100)
    said = ssh.read(done.stdout.decode(errors="replace"), "m")
    assert said and said.keys() == GOOD.keys()
    assert "root" in said["accounts"].text and said["time"].text.isdigit()


def test_the_command(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    def opened(target: str, ask: object) -> Machine:
        return good(open_files="/srv/shop/.env")

    monkeypatch.setattr("paraxyte.app.open_machine", opened)
    assert check.main(["--vps", "me@shop.test", "--no-open"]) == 0
    said = capsys.readouterr().out
    assert "No serious issues found." in said and "/srv/shop/.env" in said
    with pytest.raises(ServerError, match="which server"):
        check.main(["--vps"])
