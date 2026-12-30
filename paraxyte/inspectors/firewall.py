"""Firewall: does the server turn away what was not let in on purpose?"""
from __future__ import annotations

import re

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Severity

TABLE = re.compile(r"^table (\w+) .*?^}", re.DOTALL | re.MULTILINE)
CHAIN = re.compile(r"^\s*chain [^{]*\{.*?^\s*\}", re.DOTALL | re.MULTILINE)
# everything that no earlier rule let in: the chain's policy, or a last rule without a condition
CLOSED = re.compile(r"policy drop|^\s*(counter packets \d+ bytes \d+ )?(drop|reject( with .*)?)$", re.MULTILINE)
OLD_CLOSED = re.compile(r"^-P INPUT DROP|^-A INPUT -j (DROP|REJECT)", re.MULTILINE)
FAMILIES = {"ip": {4}, "ip6": {6}, "inet": {4, 6}}
WHERE = "firewall"


class Firewall(Inspector):
    name = "firewall"
    checks = "the firewall"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding]:
        self.need_admin(machine)
        if not machine.missing("nft") and machine.said["nft"].code:
            raise ScanFailed("the firewall's rules could not be read.")
        closed = closed_families(machine)
        first = f"Let SSH in first, or you lock yourself out: sudo ufw allow {ssh_port(machine)}/tcp. "
        if 4 not in closed:
            return [self.finding(
                "no-firewall", "No firewall turns away what you did not let in", Severity.MEDIUM, WHERE,
                f"{first}Then do the same for 80 and 443 if it runs a site, and switch it on with: sudo ufw enable. "
                "If your provider has a firewall in front of the server, that one can't be seen from here.",
            )]
        if 6 not in closed and machine.lines("ipv6"):
            return [self.finding("no-firewall-ipv6", "The firewall does not cover IPv6", Severity.MEDIUM, WHERE)]
        return []


def closed_families(machine: Machine) -> set[int]:
    closed: set[int] = set()
    for table in TABLE.finditer(machine.text("nft")):
        chains = [chain[0] for chain in CHAIN.finditer(table[0]) if "hook input" in chain[0]]
        if any(CLOSED.search(chain) for chain in chains):
            closed |= FAMILIES.get(table[1], set())
    if closed:
        return closed
    ufw = machine.text("ufw")
    if "Status: active" in ufw and re.search(r"(deny|reject) \(incoming\)", ufw):
        return {4, 6}
    return {4} if OLD_CLOSED.search(machine.text("iptables")) else set()


def ssh_port(machine: Machine) -> str:
    """Where SSH really listens comes first: the settings can say something else until SSH restarts."""
    rows = [row for row in machine.lines("ports") if '(("sshd"' in row]
    found = re.search(r":(\d+)\s", rows[0]) if rows else re.search(r"^port (\d+)", machine.text("ssh"), re.MULTILINE)
    return found[1] if found else "22"
