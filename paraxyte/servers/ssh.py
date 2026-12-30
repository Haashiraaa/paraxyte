"""Looks at a server from the inside, over the person's own SSH login. It only reads, and leaves nothing behind.

The `ssh` program of this computer does the connecting, so keys, passphrases and ~/.ssh/config work as always."""
from __future__ import annotations

import re
import secrets
import shutil
import socket
import subprocess
from collections.abc import Callable
from ipaddress import ip_address
from pathlib import Path
from shlex import quote

from paraxyte.exceptions.errors import ServerError
from paraxyte.schemas import Answer, Machine

SCRIPT = Path(__file__).parent / "look.sh"
TARGET = re.compile(r"(ssh://)?[\w.][\w.@:%\[\]-]*/?")      # never a leading dash, which ssh would read as an option
WAIT = 180              # seconds, with the time to type a passphrase
TRIES = 3
Ask = Callable[[str], str]


def open_machine(target: str, ask: Ask | None = None) -> Machine:
    """Uses sudo when it can. `ask` gets the password for it from the person, and nothing means going on without."""
    if not TARGET.fullmatch(target):
        raise ServerError(f"{target!r} is not a server to log in to. Give one like me@203.0.113.7.")
    said = look(target, _command(as_admin=False), b"", asks=ask is not None)
    if said is None:
        raise ServerError(f"{target} let you in but did not answer as expected. Paraxyte can only look at Linux servers.")
    if ask and said["user"].text != "0":
        said = _with_password(target, ask) or said
    return Machine(target, said["user"].text == "0", said, public_address(target))


def _with_password(target: str, ask: Ask) -> dict[str, Answer] | None:
    for _ in range(TRIES):
        if not (password := ask(target)):
            return None
        if said := look(target, _command(as_admin=True), f"{password}\n".encode(), asks=True):
            return said
        print("sudo did not accept that.")
    return None


def _command(as_admin: bool) -> Callable[[str], str]:
    """The script goes in the command and only the password over the input, so neither can be taken for the other."""
    def build(mark: str) -> str:
        script = quote(f"mark={mark}\n{SCRIPT.read_text(encoding='utf-8')}")
        if as_admin:
            return f"sudo -k -S sh -c {script}"
        easy = f's={script}; if sudo -n true 2>/dev/null; then sudo -n sh -c "$s"; else sh -c "$s"; fi'
        return f"sh -c {quote(easy)}"

    return build


def look(target: str, command: Callable[[str], str], sent: bytes, asks: bool) -> dict[str, Answer] | None:
    """What the server said, or None when the script did not run to its end."""
    mark = f"paraxyte-{secrets.token_hex(8)}"
    quiet = [] if asks else ["-o", "BatchMode=yes"]         # with nobody there, a question would wait forever
    line = [_ssh(), "-T", "-o", "ConnectTimeout=15", *quiet, "--", target, command(mark)]
    try:
        done = subprocess.run(line, input=sent, capture_output=True, timeout=WAIT)
    except subprocess.TimeoutExpired:
        raise ServerError(f"{target} did not answer within {WAIT} seconds.") from None
    if done.returncode == 255:      # ssh's own number for a connection that failed
        said = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise ServerError(f"could not log in to {target}: {said[-1] if said else 'ssh gave no reason'}")
    return read(done.stdout.decode("utf-8", errors="replace"), mark)


def _ssh() -> str:
    if program := shutil.which("ssh"):
        return program
    raise ServerError("the program ssh is missing on this computer. Install OpenSSH's client first.")


def read(text: str, mark: str) -> dict[str, Answer] | None:
    if f"\n{mark} end\n" not in text.replace("\r\n", "\n"):
        return None
    parts = re.findall(rf"^{mark} ([\w-]+)\n(.*?)\n{mark} = (\d+)$", text.replace("\r\n", "\n"), re.DOTALL | re.MULTILINE)
    return {name: Answer(said.strip(), int(code)) for name, said, code in parts}


def public_address(target: str) -> str:
    """Where the internet finds the server. Empty when this computer can't tell, such as inside a private network."""
    done = subprocess.run([_ssh(), "-G", "--", target], capture_output=True, stdin=subprocess.DEVNULL, timeout=15)
    rows = (row.split(None, 1) for row in done.stdout.decode("utf-8", errors="replace").splitlines())
    settings = {row[0]: row[1] for row in rows if len(row) == 2}
    if any(settings.get(way, "none") != "none" for way in ("proxyjump", "proxycommand")):
        return ""
    try:
        port = int(settings.get("port", "22"))
        found = str(socket.getaddrinfo(settings.get("hostname", ""), port, type=socket.SOCK_STREAM)[0][4][0])
        usable = ip_address(found.split("%")[0]).is_global and answers(found, port)
    except (OSError, ValueError):
        return ""
    return found if usable else ""


def answers(address: str, port: int, timeout: float = 4) -> bool:
    """Connects and hangs up at once, without sending anything."""
    try:
        socket.create_connection((address, port), timeout).close()
    except OSError:
        return False
    return True
