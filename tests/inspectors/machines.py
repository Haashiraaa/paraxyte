"""A server that is locked down well, as it described itself, and ways to spoil it."""
from __future__ import annotations

from paraxyte.schemas import Answer, Machine

RULES = """port 22
permitrootlogin no
passwordauthentication no
kbdinteractiveauthentication no
permitemptypasswords no
authenticationmethods any"""
NFT = """table ip filter {
	chain INPUT {
		type filter hook input priority filter; policy drop;
		tcp dport 22 counter packets 0 bytes 0 accept
	}
}
table ip6 filter {
	chain INPUT {
		type filter hook input priority filter; policy drop;
	}
}"""
SUPPORT = """version,codename,series,created,release,eol,eol-server,eol-esm
24.04 LTS,Noble Numbat,noble,2023-10-26,2024-04-25,2029-05-31,2029-05-31,2034-04-25"""
GOOD = {
    "user": "0",
    "system": 'PRETTY_NAME="Ubuntu 24.04 LTS"\nVERSION_CODENAME=noble\nID=ubuntu',
    "time": "1798588800",        # 30 December 2026
    "people": "root:x:0:0:root:/root:/bin/bash\nada:x:1000:1000::/home/ada:/bin/bash",
    "groups": "sudo:x:27:ada\nusers:x:100:",
    "accounts": "root\nada",
    "ssh": f"account root\n{RULES}\naccount ada\n{RULES}",
    "passwords": "root P 2026-01-01 0 99999 7 -1\nada P 2026-01-01 0 99999 7 -1",
    "keys": "ada 1",
    "free-sudo": "",
    "guards": "inactive\ninactive\ninactive",
    "ufw": "Status: active\nDefault: deny (incoming), allow (outgoing)",
    "nft": NFT,
    "iptables": "",
    "ipv6": "2: eth0 inet6 2001:db8::1/64 scope global",
    "ports": (
        'LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=10,fd=3))\n'
        'LISTEN 0 128 *:443 *:* users:(("caddy",pid=11,fd=3))\n'
        'LISTEN 0 128 127.0.0.1:5432 0.0.0.0:* users:(("postgres",pid=12,fd=3))\n'
        'LISTEN 0 128 127.0.0.53%lo:53 0.0.0.0:* users:(("systemd-resolve",pid=14,fd=3))\n'
        'LISTEN 0 128 127.0.0.1:8000 0.0.0.0:* users:(("gunicorn",pid=13,fd=3))'
    ),
    "programs": "10 root sshd\n11 caddy caddy\n12 postgres postgres\n13 shop gunicorn",
    "updates": "Listing...",
    "updates-asked": "1798580000",
    "updates-settings": 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";',
    "updates-program": "/usr/bin/unattended-upgrade",
    "updates-timer": "enabled",
    "support": SUPPORT,
    "restart": Answer("", 2),
    "open-files": "",
    "postgres-rules": "local||peer\nhost|127.0.0.1|scram-sha-256",
    "postgres-admins": "",
}


def machine(admin: bool = True, address: str = "", **changed: str | Answer) -> Machine:
    """Names are written with _ in place of the dash."""
    said = {**GOOD, **{name.replace("_", "-"): value for name, value in changed.items()}}
    answers = {name: value if isinstance(value, Answer) else Answer(value) for name, value in said.items()}
    return Machine("me@shop.test", admin, answers, address)


def rules(root: str = RULES, ada: str = RULES) -> str:
    return f"account root\n{root}\naccount ada\n{ada}"
