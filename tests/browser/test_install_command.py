"""A person can have Paraxyte twice, so the advice has to be about the copy that is running."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from paraxyte.browser.visit import install_command


def test_pipx_is_only_named_when_pipx_installed_this_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    assert install_command() == f'{sys.executable} -m pip install "paraxyte[design]"'

    (tmp_path / "pipx_metadata.json").write_text("{}")
    assert install_command() == 'pipx install --force "paraxyte[design]"'
