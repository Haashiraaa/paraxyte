from __future__ import annotations

from typing import Any

import pytest

from paraxyte.config.settings import Settings
from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors import ports
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Answer, Finding, Machine, Note, Severity
from tests.inspectors.machines import GOOD, NFT, RULES, machine, rules

PASSWORDS = RULES.replace("passwordauthentication no", "passwordauthentication yes")
ROOT_TOO = PASSWORDS.replace("permitrootlogin no", "permitrootlogin yes")


def look(name: str, target: Machine) -> dict[str, Finding]:
    found = Inspector.get(name)().inspect(target, 5)
    return {item.title: item for item in found if isinstance(item, Finding)}


def notes(name: str, target: Machine) -> str:
    return " ".join(item.text for item in Inspector.get(name)().inspect(target, 5) if isinstance(item, Note))


@pytest.mark.parametrize("name", [choice.name for choice in Settings().inspectors])
def test_a_server_that_is_locked_down_has_no_problems(name: str):
    assert look(name, machine()) == {}


def test_logins_with_a_password_are_found():
    found = look("ssh", machine(ssh=rules(ROOT_TOO, PASSWORDS)))
    assert {title: one.severity for title, one in found.items()} == {
        "root can log in with a password": Severity.HIGH,
        "ada can log in with a password": Severity.HIGH,
        "Nothing stops someone who keeps guessing passwords": Severity.MEDIUM,
    }
    assert len(look("ssh", machine(ssh=rules(ROOT_TOO, PASSWORDS), guards="active"))) == 2


@pytest.mark.parametrize(("changed", "why"), [
    ({"passwords": "root L\nada L"}, "a locked password opens nothing"),
    ({"ssh": rules(ada=f"{PASSWORDS}\nallowusers bob@10.0.0.1")}, "ada is not on the list"),
    ({"ssh": rules(ada=f"{PASSWORDS}\ndenyusers ad*")}, "ada is shut out"),
    ({"ssh": rules(ada=PASSWORDS.replace("methods any", "methods publickey,password"))}, "a key is needed as well"),
    ({"ssh": rules(root=PASSWORDS)}, "root may not log in at all"),
])
def test_a_password_that_opens_nothing_is_no_problem(changed: dict[str, Any], why: str):
    assert look("ssh", machine(**{"ssh": rules(ada=PASSWORDS), **changed})) == {}, why


def test_an_empty_password_and_a_root_key_are_found():
    empty = PASSWORDS.replace("permitemptypasswords no", "permitemptypasswords yes")
    found = look("ssh", machine(ssh=rules(ada=empty), passwords="root P\nada NP"))
    assert found["ada can log in without a password"].severity is Severity.CRITICAL
    key = RULES.replace("permitrootlogin no", "permitrootlogin prohibit-password")
    assert list(look("ssh", machine(ssh=rules(root=key)))) == ["root can log in directly, with a key"]


@pytest.mark.parametrize("name", ["ssh", "firewall", "postgres"])
def test_without_sudo_it_did_not_run(name: str):
    with pytest.raises(ScanFailed, match="sudo"):
        look(name, machine(admin=False))


@pytest.mark.parametrize(("name", "changed", "said"), [
    ("ssh", {"ssh": Answer("", 127)}, "sshd was not found"),
    ("ssh", {"ssh": Answer("account root", 1)}, "did not give its settings"),
    ("firewall", {"nft": Answer("", 1)}, "could not be read"),
    ("ports", {"ports": Answer("", 127)}, "which ports"),
    ("updates", {"updates": Answer("", 127)}, "Ubuntu and Debian"),
    ("files", {"open_files": Answer("", 127)}, "could not look"),
    ("postgres", {"postgres_rules": Answer("", 2)}, "did not answer"),
])
def test_no_answer_is_never_a_clean_result(name: str, changed: dict[str, Any], said: str):
    with pytest.raises(ScanFailed, match=said):
        look(name, machine(**changed))


def test_accounts_with_too_much_power():
    people = f"{GOOD['people']}\nbackup:x:0:0::/:/bin/sh"
    found = look("accounts", machine(people=people, free_sudo="ada ALL=(ALL) NOPASSWD: ALL\nbob ALL=NOPASSWD: /bin/ls"))
    assert [(title, one.severity) for title, one in found.items()] == [
        ("backup is a second root account", Severity.HIGH), ("ada can become root without a password", Severity.LOW),
    ]


def test_the_accounts_are_named_so_the_person_can_check_them():
    said = notes("accounts", machine(groups="sudo:x:27:ada\ndocker:x:999:bob"))
    assert "shell: root and ada (1 SSH key)" in said and "Administrators: ada, bob and root." in said


OPEN = NFT.replace("policy drop", "policy accept")
LAST = OPEN.replace("0 accept", "0 accept\n\t\tcounter packets 1 bytes 40 reject with icmpx admin-prohibited")


@pytest.mark.parametrize(("changed", "found"), [
    ({"nft": OPEN, "ufw": "Status: inactive"}, ["No firewall turns away what you did not let in"]),
    ({"nft": Answer("", 127), "ufw": Answer("", 127)}, ["No firewall turns away what you did not let in"]),
    ({"nft": OPEN.replace("hook input", "hook forward") + NFT.replace("hook input", "hook forward"), "ufw": ""},
     ["No firewall turns away what you did not let in"]),
    ({"nft": NFT.split("table ip6")[0]}, ["The firewall does not cover IPv6"]),
    ({"nft": NFT.split("table ip6")[0], "ipv6": ""}, []),
    ({"nft": LAST, "ipv6": ""}, []),
    ({"nft": Answer("", 127), "ufw": "", "iptables": "-P INPUT DROP", "ipv6": ""}, []),
])
def test_firewalls(changed: dict[str, Any], found: list[str]):
    assert list(look("firewall", machine(**changed))) == found


def test_the_port_of_ssh_is_let_in_before_the_firewall_closes():
    moved = GOOD["ports"]
    assert isinstance(moved, str)
    [found] = look("firewall", machine(nft="", ufw="", ports=moved.replace("0.0.0.0:22 ", "0.0.0.0:2222 "))).values()
    assert "sudo ufw allow 2222/tcp" in found.advice


LISTENING = """LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=10,fd=3))
LISTEN 0 128 0.0.0.0:5432 0.0.0.0:* users:(("docker-proxy",pid=20,fd=3))
LISTEN 0 128 [::]:5432 [::]:* users:(("docker-proxy",pid=21,fd=3))
LISTEN 0 128 *:6379 *:* users:(("redis-server",pid=22,fd=3))
LISTEN 0 128 172.17.0.1:9200 0.0.0.0:* users:(("java",pid=24,fd=3))
LISTEN 0 128 0.0.0.0:8000 0.0.0.0:* users:(("python3",pid=23,fd=3))"""


def test_ports_that_strangers_can_reach(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ports, "answers", lambda address, port: port != 6379)
    target = machine(address="203.0.113.7", ports=LISTENING, programs="20 root docker-proxy\n23 root python3")
    found = look("ports", target)
    assert {title: (one.severity, one.file) for title, one in found.items()} == {
        "PostgreSQL can be reached from outside the server": (Severity.HIGH, "port 5432"),
        "Redis listens to the whole network": (Severity.LOW, "port 6379"),
        "python3 can be reached from outside the server": (Severity.MEDIUM, "port 8000"),
        "python3 runs as root": (Severity.MEDIUM, "port 8000"),
    }
    assert "127.0.0.1:5432:5432" in found["PostgreSQL can be reached from outside the server"].advice


def test_ports_that_could_not_be_tried_are_not_called_open_or_closed(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ports, "answers", lambda *_: pytest.fail("nothing may be tried"))
    target = machine(ports=LISTENING, programs="")
    assert {one.severity for one in look("ports", target).values()} == {Severity.MEDIUM}
    assert "ports 5432, 6379, 8000" in notes("ports", target)


def test_updates():
    waiting = "Listing...\ncurl/noble-updates,noble-security 8.5 amd64 [upgradable from: 8.4]\njq/noble-updates 2 amd64 [upgradable from: 1]"
    found = look("updates", machine(updates=waiting, updates_timer="disabled", restart="", updates_asked="1790000000"))
    assert list(found) == [
        "1 security update not installed", "Automatic security updates are off", "An update waits for a restart",
        "The server last looked for updates 99 days ago",
    ]
    assert "not known when" in notes("updates", machine(updates_asked=""))


@pytest.mark.parametrize(("ends", "severity"), [("2025-05-31,2030-04-25", Severity.MEDIUM), ("2025-05-31,2026-04-25", Severity.HIGH)])
def test_a_system_without_updates(ends: str, severity: Severity):
    old = str(GOOD["support"]).replace("2029-05-31,2034-04-25", ends)
    [found] = look("updates", machine(support=old)).values()
    assert found.severity is severity
    assert "until when" in notes("updates", machine(support=Answer("", 1)))


def test_debian_counts_its_longer_support():
    table = "version,codename,series,created,release,eol,eol-lts,eol-elts\n12,Bookworm,noble,2021-08-14,2023-06-10,2026-06-10,2028-06-30,2033-06-30"
    assert look("updates", machine(support=table)) == {}


def test_a_file_with_passwords_that_everyone_can_read():
    [found] = look("files", machine(open_files="/srv/my shop/.env\n/srv/shop/.env.example")).values()
    assert found.file == "/srv/my shop/.env" and "chmod 600 '/srv/my shop/.env'" in found.advice


@pytest.mark.parametrize(("rule", "severity"), [("host|0.0.0.0|trust", Severity.CRITICAL), ("host|all|trust", Severity.CRITICAL), ("local||trust", Severity.MEDIUM)])
def test_a_database_without_a_password(rule: str, severity: Severity):
    [found] = look("postgres", machine(postgres_rules=rule)).values()
    assert found.severity is severity


def test_a_database_account_with_all_the_power():
    assert list(look("postgres", machine(postgres_admins="shop"))) == ["shop may do everything in PostgreSQL"]
    assert "not found" in notes("postgres", machine(postgres_rules=Answer("", 127)))


def test_root_is_already_root():
    """Some providers write this line for root too. It gives root nothing new."""
    assert look("accounts", machine(free_sudo="root ALL=(ALL) NOPASSWD: ALL")) == {}
    both = "root ALL=(ALL) NOPASSWD: ALL\nada ALL=(ALL) NOPASSWD: ALL"
    assert list(look("accounts", machine(free_sudo=both))) == ["ada can become root without a password"]
