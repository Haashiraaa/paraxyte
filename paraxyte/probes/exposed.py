"""Exposed files: can anyone open what was never meant to be public?

What is in such a file is looked at only to recognise it. It is never shown, saved or sent anywhere."""
from __future__ import annotations

import re
import tomllib
from functools import lru_cache
from pathlib import Path

import httpx

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.probes.base import Probe
from paraxyte.schemas import ExposedPath, Finding, Server
from paraxyte.servers.proof import need_proof
from paraxyte.servers.visit import get

PATHS = Path(__file__).parent / "exposed.toml"


@lru_cache
def load_paths() -> tuple[ExposedPath, ...]:
    rows = tomllib.loads(PATHS.read_text(encoding="utf-8"))["path"]
    return tuple(ExposedPath.model_validate(row) for row in rows)


class Exposed(Probe):
    name = "exposed"
    checks = "private files and debug pages that anyone can open"

    def look(self, server: Server, timeout: int) -> list[Finding]:
        """One request at a time, so a small server does not notice."""
        need_proof(server)
        found = [self._try(path, server, timeout) for path in load_paths()]
        return [finding for finding in found if finding]

    def _try(self, wanted: ExposedPath, server: Server, timeout: int) -> Finding | None:
        url = server.url + wanted.path
        try:
            page = get(url, timeout)
        except httpx.HTTPError as exc:
            raise ScanFailed(f"the server stopped answering at {wanted.path}: {exc}") from exc
        if page.status not in wanted.status or not re.search(wanted.looks_like, page.text):
            return None
        return self.finding(wanted.topic, wanted.title, wanted.severity, url)
