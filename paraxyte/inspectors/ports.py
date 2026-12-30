"""Ports: what can strangers connect to, and does it run as root?

The server says what is listening. This computer then tries to connect to those ports, which also sees past a
firewall at the provider, and past Docker, which opens its ports around ufw."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Note, PrivateService, Severity
from paraxyte.servers.ssh import answers

SERVICES = Path(__file__).parent / "ports.toml"
MEANT = {80, 443}               # for visitors
ENTRY = ("sshd", "systemd")     # systemd holds the SSH port on newer Ubuntu
APPS = re.compile(r"python|gunicorn|uvicorn|node|php|ruby|puma|java|dotnet|deno|bun")
MOST = 60
DOCKER = "Docker opens its ports past ufw. Publish it as 127.0.0.1:{port}:{port}, so that only the server itself can use it."


@dataclass(frozen=True)
class Listener:
    port: int
    program: str                # empty when it could not be seen
    user: str
    outside: bool               # not only for the server itself


@lru_cache
def load_services() -> list[PrivateService]:
    rows = tomllib.loads(SERVICES.read_text(encoding="utf-8"))["service"]
    return [PrivateService.model_validate(row) for row in rows]


class Ports(Inspector):
    name = "ports"
    checks = "what can be reached from outside"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding | Note]:
        if machine.said["ports"].code:
            raise ScanFailed("the server could not say which ports are in use.")
        found = list(listeners(machine))
        outside = list({one.port: one for one in found if one.outside and not meant(one, machine)}.values())[:MOST]
        reached = reachable(outside, machine.address)
        return [*self._open(outside, reached), *self._as_root(found), *self._untested(machine, outside)]

    def _open(self, outside: Iterable[Listener], reached: dict[int, bool]) -> Iterator[Finding]:
        for one in outside:
            service = service_of(one)
            name = service.name if service else one.program or "A program"
            advice = DOCKER.format(port=one.port) if one.program == "docker-proxy" else ""
            where = f"port {one.port}"
            if reached.get(one.port):
                severity = service.severity if service else Severity.MEDIUM
                yield self.finding("open-port", f"{name} can be reached from outside the server", severity, where, advice)
            elif service:
                severity = Severity.LOW if one.port in reached else Severity.MEDIUM
                yield self.finding("wide-port", f"{name} listens to the whole network", severity, where, advice)

    def _as_root(self, found: Iterable[Listener]) -> Iterator[Finding]:
        for name, port in sorted({(one.program, one.port) for one in found if one.user == "root" and APPS.match(one.program)}):
            yield self.finding("runs-as-root", f"{name} runs as root", Severity.MEDIUM, f"port {port}")

    def _untested(self, machine: Machine, outside: list[Listener]) -> Iterator[Note]:
        if outside and not machine.address:
            ports = ", ".join(str(one.port) for one in outside)
            yield Note(self.name, (
                f"Not tested from outside, because this computer reaches the server over a private way: ports {ports}. "
                "The server listens on them, and a firewall may still close them."
            ))


def listeners(machine: Machine) -> Iterator[Listener]:
    owners = {row.split()[0]: row.split()[1] for row in machine.lines("programs") if len(row.split()) > 2}
    for row in machine.lines("ports"):
        columns = row.split()
        address, _, port = columns[3].rpartition(":") if len(columns) > 3 else ("", "", "")
        if port.isdigit():
            program = re.search(r'\(\("([^"]+)",pid=(\d+)', row)
            name, user = (program[1], owners.get(program[2], "")) if program else ("", "")
            yield Listener(int(port), name, user, for_outside(address))


def for_outside(address: str) -> bool:
    """An address in a private network, such as Docker's own, is not for strangers."""
    if (plain := address.strip("[]").split("%")[0]) in ("*", "0.0.0.0", "::"):
        return True
    try:
        return ip_address(plain).is_global
    except ValueError:
        return True


def meant(one: Listener, machine: Machine) -> bool:
    entries = set(re.findall(r"^port (\d+)", machine.text("ssh"), re.MULTILINE)) or {"22"}
    return one.port in MEANT or one.program == "sshd" or (str(one.port) in entries and one.program in ("", *ENTRY))


def reachable(outside: list[Listener], address: str) -> dict[int, bool]:
    """Empty when it can't be tested from here."""
    if not address or not outside:
        return {}
    with ThreadPoolExecutor(max_workers=20) as pool:
        ports = [one.port for one in outside]
        return dict(zip(ports, pool.map(lambda port: answers(address, port), ports), strict=True))


def service_of(one: Listener) -> PrivateService | None:
    return next((s for s in load_services() if one.port == s.port or one.program in s.programs), None)
