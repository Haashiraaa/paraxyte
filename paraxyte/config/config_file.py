"""Changes one choice in `config.toml`, and leaves the rest as the person wrote it."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from haashi.utility import FileHandler

from paraxyte.config.settings import get_settings, home
from paraxyte.exceptions.errors import SettingsError

TABLE = re.compile(r"^\[sandbox\][^\n]*\n(?:(?!\[)[^\n]*\n)*", re.MULTILINE)
NAME = re.compile(r"^name\s*=[^\n]*", re.MULTILINE)


def choose_sandbox(name: str) -> Path:
    path = home() / "config.toml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    changed = with_sandbox(text, name)
    if tomllib.loads(changed).get("sandbox", {}).get("name") != name:
        raise SettingsError(f'write name = "{name}" under [sandbox] in {path} yourself. It could not be changed.')
    path.parent.mkdir(parents=True, exist_ok=True)
    FileHandler().save_txt(changed, path)
    get_settings.cache_clear()
    return path


def with_sandbox(text: str, name: str) -> str:
    text = text if not text or text.endswith("\n") else f"{text}\n"
    line, table = f'name = "{name}"', TABLE.search(text)
    if not table:
        return f"{text}\n[sandbox]\n{line}\n".lstrip("\n")
    old = table[0]
    new = NAME.sub(line, old, count=1) if NAME.search(old) else old.replace("\n", f"\n{line}\n", 1)
    return text.replace(old, new, 1)
