"""Writes secrets to `.env` in Paraxyte's home folder, which only its owner can read."""
from __future__ import annotations

from pathlib import Path

from haashi.utility import FileHandler

from paraxyte.config.settings import get_settings, home


def save_secret(name: str, value: str) -> Path:
    """Replaces the line for `name`, and keeps the others."""
    path = home() / ".env"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    others = [line for line in lines if not line.startswith(f"{name}=")]
    FileHandler().save_txt("\n".join([*others, f"{name}={value}", ""]), path)
    path.chmod(0o600)
    get_settings.cache_clear()
    return path
