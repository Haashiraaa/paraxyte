"""The sites that the person said are theirs, or that they may check. Their answer is asked for once and kept here.

It is their word, not proof. That is enough to ask for public addresses, and never enough for an attack."""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from haashi.utility import FileHandler

from paraxyte.config.settings import home
from paraxyte.exceptions.errors import SiteNotYours
from paraxyte.schemas import Server
from paraxyte.servers.visit import on_this_computer, site


def path() -> Path:
    return home() / "sites.txt"


def saved() -> set[str]:
    lines = path().read_text(encoding="utf-8").splitlines() if path().exists() else []
    return {line.strip().lower() for line in lines if line.strip()}


def is_yours(url: str) -> bool:
    return on_this_computer(url) or site(url) in saved()


def remember(url: str) -> None:
    save(saved() | {site(url)})


def forget(url: str) -> None:
    save(saved() - {site(url)})


def save(sites: Iterable[str]) -> None:
    path().parent.mkdir(parents=True, exist_ok=True)
    FileHandler().save_txt("".join(f"{name}\n" for name in sorted(sites)), path())


def need_yes(server: Server) -> None:
    if not server.yours:
        command = f"paraxyte setup server {site(server.url)}"
        raise SiteNotYours(f"it only runs on a site that you said is yours. Run `{command}` in a terminal to say so.")
