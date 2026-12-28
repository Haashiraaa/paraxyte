from __future__ import annotations

from pathlib import Path

import pytest

from paraxyte.config.settings import get_settings
from paraxyte.scripts.setup import sandbox

OTHERS = '# mine\nbudget = "some"\n\n[[scanners]]\nname = "ruff"\n'


@pytest.mark.parametrize("before", [
    "", OTHERS, OTHERS.rstrip(), OTHERS + '\n[sandbox]\nname = "docker"\nsettings = { image = "python:3.13-slim" }\n',
    '[sandbox]\nsettings = { image = "a" }\n' + OTHERS.split("\n\n")[1],
])
def test_only_the_sandbox_changes(own_home: Path, before: str, capsys: pytest.CaptureFixture[str]):
    own_home.mkdir()
    (own_home / "config.toml").write_text(before)
    sandbox.main(["computer"])
    assert "can reach your files" in capsys.readouterr().out
    after = (own_home / "config.toml").read_text()
    assert get_settings().sandbox.name == "computer"
    assert set(before.splitlines()) - {'name = "docker"'} <= set(after.splitlines())
    sandbox.main(["docker"])
    assert get_settings().sandbox.name == "docker"


def test_docker_is_the_default(capsys: pytest.CaptureFixture[str]):
    sandbox.main([])
    assert "Docker" in capsys.readouterr().out
