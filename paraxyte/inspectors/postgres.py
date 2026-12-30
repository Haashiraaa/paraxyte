"""Postgres: does the database ask for a password, and who may do everything in it?"""
from __future__ import annotations

from collections.abc import Iterator

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Note, Severity
from paraxyte.wording import listed

HERE = ("127.0.0.1", "::1", "samehost", "localhost", "")       # empty: the socket on the server itself
RULES = "pg_hba.conf"


class Postgres(Inspector):
    name = "postgres"
    checks = "database logins"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding | Note]:
        if machine.missing("postgres-rules"):
            return [Note(self.name, "PostgreSQL was not found on the server itself. One inside Docker is not looked at.")]
        self.need_admin(machine)
        if machine.said["postgres-rules"].code or machine.said["postgres-admins"].code:
            raise ScanFailed("PostgreSQL did not answer. It may be switched off.")
        return [*self._trusted(machine), *self._admins(machine)]

    def _trusted(self, machine: Machine) -> Iterator[Finding]:
        rows = [row.split("|") for row in machine.lines("postgres-rules")]
        trusted = [row[1] for row in rows if len(row) == 3 and row[2] == "trust"]
        if any(address.split("/")[0] not in HERE for address in trusted):
            title = "PostgreSQL lets other computers in without a password"
            yield self.finding("database-trust", title, Severity.CRITICAL, RULES)
        elif trusted:
            title = "PostgreSQL lets every account on the server in without a password"
            yield self.finding("database-trust", title, Severity.MEDIUM, RULES)

    def _admins(self, machine: Machine) -> Iterator[Finding]:
        if names := machine.lines("postgres-admins"):
            title = f"{listed(names)} may do everything in PostgreSQL"
            yield self.finding("database-admin", title, Severity.MEDIUM, "PostgreSQL accounts")
