"""Every setting. They come from `config.toml` in Paraxyte's home folder (~/.paraxyte), and secrets from `.env` there.

They are never read from the project being checked, which may not be trustworthy."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from paraxyte.exceptions.errors import SettingsError
from paraxyte.schemas import Budget, GithubSignIn, PluginChoice


def home() -> Path:
    """Where settings, reports and error logs live. PARAXYTE_HOME moves it."""
    return Path(os.environ.get("PARAXYTE_HOME") or Path.home() / ".paraxyte").expanduser()


def _choices(*names: str) -> list[PluginChoice]:
    return [PluginChoice(name=name) for name in names]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PARAXYTE_", extra="forbid")

    budget: Budget = Budget.FREE
    source: PluginChoice = PluginChoice(name="local")
    # when several find the same problem, the wording of the first one here is used
    scanners: list[PluginChoice] = _choices("opengrep", "bandit", "ruff", "osv", "gitleaks")
    explainer: PluginChoice = PluginChoice(name="standard")
    probes: list[PluginChoice] = _choices("encryption", "headers", "exposed", "secrets", "software", "design")
    inspectors: list[PluginChoice] = _choices("ssh", "accounts", "firewall", "ports", "updates", "files", "postgres")
    sandbox: PluginChoice = PluginChoice(name="docker")
    reporters: list[PluginChoice] = _choices("terminal", "browser")
    github_token: SecretStr | None = Field(default=None, description="read-only, see .env.example")
    github_sign_in: GithubSignIn | None = Field(default=None, description="made by `paraxyte setup github`")
    server_key: SecretStr | None = Field(default=None, description="not used any more: up to 0.13 it was saved in .env")
    scan_timeout: int = Field(default=300, ge=10, le=3600, description="seconds for each scanner")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        toml = TomlConfigSettingsSource(settings_cls, home() / "config.toml")
        secrets = DotEnvSettingsSource(settings_cls, env_file=home() / ".env")
        return init_settings, env_settings, secrets, toml


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except (ValidationError, ValueError) as exc:
        raise SettingsError(f"fix the settings in {home() / 'config.toml'}: {exc}") from exc
