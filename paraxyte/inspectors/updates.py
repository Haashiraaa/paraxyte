"""Updates: does the server get its security repairs, and does it use them?"""
from __future__ import annotations

import csv
import re
from collections.abc import Iterator
from datetime import UTC, date, datetime

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Note, Severity
from paraxyte.wording import plural

WHERE = "system updates"
OLD_LIST = 14       # days
SWITCH = re.compile(r'^APT::Periodic::Unattended-Upgrade "(?!0")[^"]+"', re.MULTILINE)


class Updates(Inspector):
    name = "updates"
    checks = "missing updates"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding | Note]:
        if machine.said["updates"].code:
            raise ScanFailed("it only knows systems that use apt, such as Ubuntu and Debian.")
        now = datetime.fromtimestamp(int(machine.text("time")), UTC)
        return [*self._ended(machine, now.date()), *self._waiting(machine), *self._stale(machine, now)]

    def _waiting(self, machine: Machine) -> Iterator[Finding]:
        rows = [row for row in machine.lines("updates") if "[upgradable" in row]
        if urgent := [row for row in rows if "security" in row.split()[0]]:
            title = f"{plural(len(urgent), 'security update')} not installed"
            yield self.finding("updates-waiting", title, Severity.MEDIUM, WHERE)
        if not automatic(machine):
            yield self.finding("no-automatic-updates", "Automatic security updates are off", Severity.MEDIUM, WHERE)
        if machine.said["restart"].code == 0:
            yield self.finding("restart-needed", "An update waits for a restart", Severity.MEDIUM, WHERE)

    def _stale(self, machine: Machine, now: datetime) -> Iterator[Finding | Note]:
        """Without a fresh list, "no updates waiting" means nothing."""
        times = [int(row) for row in machine.lines("updates-asked") if row.isdigit()]
        if not times:
            yield Note(self.name, "It is not known when the server last looked for updates, so some may be missing here.")
        elif (days := (now - datetime.fromtimestamp(max(times), UTC)).days) > OLD_LIST:
            title = f"The server last looked for updates {days} days ago"
            yield self.finding("updates-not-looked-for", title, Severity.MEDIUM, WHERE)

    def _ended(self, machine: Machine, today: date) -> Iterator[Finding | Note]:
        system = dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', machine.text("system"), re.MULTILINE))
        name = system.get("PRETTY_NAME", "The system")
        ends = last_days(machine.text("support"), system.get("VERSION_CODENAME", ""))
        if not ends:
            yield Note(self.name, f"It could not be seen until when {name} gets security updates.")
        elif today > ends[0]:
            paid = len(ends) > 1 and today <= ends[1]
            title = f"{name} gets no more free security updates" if paid else f"{name} gets no more security updates"
            yield self.finding("system-ended", title, Severity.MEDIUM if paid else Severity.HIGH, WHERE)


def last_days(table: str, codename: str) -> list[date]:
    """The last day of the free updates, and of the paid ones where they exist."""
    row = next((row for row in csv.DictReader(table.splitlines()) if codename and row.get("series") == codename), {})
    columns = ("eol-server", "eol-esm") if "eol-server" in row else ("eol-lts", "eol-elts")
    found = [row.get(column) or "" for column in columns]
    if not found[0]:
        found = [row.get("eol") or "", found[1]]
    return [date.fromisoformat(day) for day in found if day]


def automatic(machine: Machine) -> bool:
    on = SWITCH.search(machine.text("updates-settings")) and machine.said["updates-program"].code == 0
    return bool(on) and machine.text("updates-timer") not in ("disabled", "masked")
