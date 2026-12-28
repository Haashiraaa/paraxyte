from __future__ import annotations

from pathlib import Path

import pytest

from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SettingsError


def test_reads_the_file_in_the_home_folder(own_home: Path):
    own_home.mkdir()
    (own_home / "config.toml").write_text('budget = "some"\n[[scanners]]\nname = "ruff"\n')
    settings = get_settings()
    assert settings.budget == "some"
    assert [choice.name for choice in settings.scanners] == ["ruff"]


@pytest.mark.parametrize("text", ['budget = "lots"', "typo = 1", "not toml"])
def test_a_mistake_is_explained(own_home: Path, text: str):
    own_home.mkdir()
    (own_home / "config.toml").write_text(text)
    with pytest.raises(SettingsError, match="config.toml"):
        get_settings()
