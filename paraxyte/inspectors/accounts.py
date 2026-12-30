"""Accounts: who has the power to change everything?"""
from __future__ import annotations

import re
from collections.abc import Iterator

from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Note, Severity
from paraxyte.wording import listed, plural

ADMIN_GROUPS = ("sudo", "wheel", "admin", "docker", "lxd")      # the last two can take over the server too
FREE = re.compile(r"^\s*(\S+)\s.*NOPASSWD:\s*ALL\b")


class Accounts(Inspector):
    name = "accounts"
    checks = "administrators"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding | Note]:
        return [*self._twins(machine), *self._free(machine), self._known(machine)]

    def _twins(self, machine: Machine) -> Iterator[Finding]:
        rows = [row.split(":") for row in machine.lines("people")]
        for name in (row[0] for row in rows if len(row) > 2 and row[2] == "0" and row[0] != "root"):
            title = f"{name} is a second root account"
            yield self.finding(f"second-root:{name}", title, Severity.HIGH, "/etc/passwd")

    def _free(self, machine: Machine) -> Iterator[Finding]:
        names = {found[1] for row in machine.lines("free-sudo") if (found := FREE.match(row))} - {"root"}
        if names:
            title = f"{listed(sorted(names))} can become root without a password"
            yield self.finding("free-sudo", title, Severity.LOW, "sudo settings")

    def _known(self, machine: Machine) -> Note:
        keys = {row.split()[0]: int(row.split()[1]) for row in machine.lines("keys")}
        logins = [f"{name} ({plural(keys[name], 'SSH key')})" if name in keys else name for name in machine.lines("accounts")]
        text = f"Check that you know them all. Accounts with a shell: {listed(logins)}. Administrators: {listed(admins(machine))}."
        unseen = "" if machine.admin else " Without sudo, not every key and administrator could be seen."
        return Note(self.name, text + unseen)


def admins(machine: Machine) -> list[str]:
    names = {"root"}
    for row in machine.lines("groups"):
        group, *_, members = row.split(":")
        if group in ADMIN_GROUPS:
            names |= {member for member in members.split(",") if member}
    return sorted(names)
