"""Bandit: security holes in Python code."""
from __future__ import annotations

import re
import sys
from typing import Any

from paraxyte.scanners.base import RULES, Scanner, relative, run_json
from paraxyte.schemas import SKIPPED_FOLDERS, Category, Finding, Project, Severity

# asserts, and the mere import or use of subprocess and pickle: true of most projects, and rarely a problem
NOT_HELPFUL = "B101,B403,B404,B603,B607,B110,B112"

TOPICS = {
    "B105": "secret-in-code", "B106": "secret-in-code", "B107": "secret-in-code",
    "B201": "debug-mode", "B301": "unsafe-loading", "B302": "unsafe-loading",
    "B506": "unsafe-loading", "B307": "code-injection", "B102": "code-injection",
    "B602": "command-injection", "B605": "command-injection", "B608": "sql-injection",
    "B324": "weak-crypto", "B303": "weak-crypto", "B311": "weak-random",
    "B308": "page-injection", "B703": "page-injection",
    "B501": "no-tls-check", "B113": "no-timeout",
}

# Bandit goes by the name a text is given to, such as `token_url`, and not by the text. These are never secrets:
NOT_A_SECRET = re.compile(
    r"|True|False|None"            # an empty text or a switch
    r"|(?i:bearer|basic)"          # a kind of token
    r"|(?=(.*_)?(PASS(WORD|WD)?|PWD|TOKEN|SECRET|KEY|LOGIN|SIGN_IN)(_|$))[A-Z][A-Z0-9]*(_[A-Z0-9]+)+"   # a name: SMTP_PASSWORD
    r"|[a-z]{2,4}[_-]"             # how a kind of token starts: ghp_
    r"|(\S+ ){4,}\S*[.!?]"         # a sentence, such as an error message
    r"|(https?:/)?/[\w./:{}-]*"    # an address or a path
)
# Letters and digits together, such as Summer_2026!, are what a real password has and a word in the code has not
REAL_SECRET = re.compile(r"(?!passw(or)?d\d?$)(?=.*[A-Za-z])(?=.*\d)[^\s{}<>]{7,}", re.IGNORECASE)
TEST_FILE = re.compile(r"(.*/)?(test/.*|test_[^/]*|[^/]*_test\.py|tests\.py|conftest\.py)")     # made-up passwords belong there
QUOTED = re.compile(r"'(.*)'", re.DOTALL)
OPENED = re.compile(r"(ZipFile|tarfile\.open|TarFile(?:\.open)?)\(")


class Bandit(Scanner):
    name = "bandit"
    checks = "security holes in Python"
    languages = ("Python",)

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        skipped = ",".join(f"*/{folder}/*" for folder in (*SKIPPED_FOLDERS, "tests"))
        command = [
            sys.executable, "-P", "-m", "bandit", "-r", ".", "-f", "json", "-q",
            "--exit-zero", "--ini", str(RULES / "bandit.ini"), "-s", NOT_HELPFUL, "-x", skipped,
        ]
        rows = run_json(command, project.root, timeout)["results"]
        return [self._finding(row, project) for row in rows if not is_harmless(row)]

    def _finding(self, row: dict[str, Any], project: Project) -> Finding:
        topic = TOPICS.get(row["test_id"], "security-other")
        secret = topic == "secret-in-code"
        file = relative(row["filename"], project.root)
        real = secret and REAL_SECRET.fullmatch(quoted(row)) and not TEST_FILE.fullmatch(file)
        # Bandit writes the password itself in its message
        kind = "A password or key is" if real else "Possible password"
        title = f"{kind} written in the code" if secret else row["issue_text"]
        return Finding(
            scanner=self.name,
            rule=row["test_id"],
            topic=topic,
            title=title.splitlines()[0],
            severity=Severity.HIGH if real else Severity(row["issue_severity"].lower()),
            category=Category.SECURITY,
            file=file,
            line=row["line_number"],
            secret=secret,
        )


def is_harmless(row: dict[str, Any]) -> bool:
    if row["test_id"] == "B202":
        return unpacks_zip(row)
    if TOPICS.get(row["test_id"]) != "secret-in-code":
        return False
    return bool(QUOTED.search(row["issue_text"]) and NOT_A_SECRET.fullmatch(quoted(row)))


def quoted(row: dict[str, Any]) -> str:
    """The text that Bandit takes for a password."""
    found = QUOTED.search(row["issue_text"])
    return found[1] if found else ""


def unpacks_zip(row: dict[str, Any]) -> bool:
    """Bandit takes every `extractall` for tarfile's, but zipfile already keeps files inside the folder."""
    before = [line for line in row["code"].splitlines() if int(line.split()[0]) <= row["line_number"]]
    opened = OPENED.findall("\n".join(before))
    return bool(opened) and opened[-1] == "ZipFile"
