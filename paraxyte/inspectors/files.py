"""Files: can every account on the server read the passwords of your app? Only names and rights are looked at."""
from __future__ import annotations

import re
from shlex import quote

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.inspectors.base import Inspector
from paraxyte.schemas import Finding, Machine, Severity

EXAMPLE = re.compile(r"example|sample|template|dist|\.md$", re.IGNORECASE)


class Files(Inspector):
    name = "files"
    checks = "files with passwords"

    def inspect(self, machine: Machine, timeout: int) -> list[Finding]:
        if machine.said["open-files"].code:
            raise ScanFailed("the server could not look for them.")
        real = [path for path in machine.lines("open-files") if not EXAMPLE.search(path.rsplit("/", 1)[-1])]
        return [
            self.finding(
                "open-env", "Every account on the server can read this .env file", Severity.MEDIUM, path,
                f"Let only its owner read it: sudo chmod 600 {quote(path)}. If your app runs as another account, make that "
                "one the owner first.",
            )
            for path in real
        ]
