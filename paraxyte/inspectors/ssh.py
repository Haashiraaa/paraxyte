"""SSH: who can log in to the server, and how?"""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from fnmatch import fnmatchcase

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Severity
from paraxyte.wording import listed

WHERE = "SSH settings"
WAYS = ("passwordauthentication", "kbdinteractiveauthentication")


@dataclass(frozen=True)
class Login:
    """What SSH allows one account, with the exceptions for that account worked out by SSH itself."""

    name: str
    rules: dict[str, list[str]]
    password: str               # P is set, NP is empty, L is locked, and nothing is not known

    def rule(self, name: str) -> str:
        return self.rules.get(name, [""])[0].lower()

    @property
    def allowed(self) -> bool:
        lists = {name: [word.split("@")[0] for row in self.rules.get(name, []) for word in row.split()]
                 for name in ("allowusers", "denyusers")}
        denied = any(fnmatchcase(self.name, pattern) for pattern in lists["denyusers"])
        listed_here = any(fnmatchcase(self.name, pattern) for pattern in lists["allowusers"])
        off = self.name == "root" and self.rule("permitrootlogin") == "no"
        return not denied and not off and (listed_here or not lists["allowusers"])

    @property
    def by_password(self) -> bool:
        if not self.allowed or self.password.startswith("L"):
            return False
        if self.name == "root" and self.rule("permitrootlogin") != "yes":
            return False
        return any(self.rule(way) == "yes" for way in WAYS) and not self._needs_key

    @property
    def _needs_key(self) -> bool:
        """Every way in that the settings name starts or ends with a key."""
        ways = self.rule("authenticationmethods").split()
        return bool(ways) and ways != ["any"] and all("publickey" in way for way in ways)

    @property
    def without_any(self) -> bool:
        return self.by_password and self.password == "NP" and self.rule("permitemptypasswords") == "yes"


class Ssh(Inspector):
    name = "ssh"
    checks = "who can log in"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding]:
        self.need_admin(machine)
        if machine.missing("ssh"):
            raise ScanFailed("sshd was not found on the server, so another program lets you in.")
        logins = list(read(machine))
        if not logins or not all(login.rules for login in logins):
            raise ScanFailed("sshd did not give its settings.")
        return list(self._judge(logins, guarded="active" in machine.lines("guards")))

    def _judge(self, logins: list[Login], guarded: bool) -> Iterator[Finding]:
        root = next((login for login in logins if login.name == "root"), None)
        others = [login.name for login in logins if login.by_password and login is not root]
        if empty := [login.name for login in logins if login.without_any]:
            yield self.finding("ssh-no-password", f"{listed(empty)} can log in without a password", Severity.CRITICAL, WHERE)
        if root and root.by_password:
            yield self.finding("ssh-root-password", "root can log in with a password", Severity.HIGH, WHERE)
        elif root and root.allowed and root.rule("permitrootlogin") != "forced-commands-only":
            yield self.finding("ssh-root", "root can log in directly, with a key", Severity.LOW, WHERE)
        if others:
            yield self.finding("ssh-password", f"{listed(others)} can log in with a password", Severity.HIGH, WHERE)
        if not guarded and any(login.by_password for login in logins):
            yield self.finding("no-guard", "Nothing stops someone who keeps guessing passwords", Severity.MEDIUM, WHERE)


def read(machine: Machine) -> Iterator[Login]:
    states = {row.split()[0]: row.split()[1] for row in machine.lines("passwords") if len(row.split()) > 1}
    for part in f"\n{machine.text('ssh')}".split("\naccount ")[1:]:
        name, *rows = part.splitlines()
        rules: dict[str, list[str]] = {}
        for row in rows:
            key, _, value = row.partition(" ")
            rules.setdefault(key.lower(), []).append(value.strip())
        yield Login(name.strip(), rules, states.get(name.strip(), ""))
