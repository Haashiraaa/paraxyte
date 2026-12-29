"""Shared fixtures. No test uses the real home folder, and only the Docker ones use the internet."""
from __future__ import annotations

import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest

from paraxyte import newer
from paraxyte.config.settings import get_settings
from paraxyte.schemas import Project

Handler = Callable[[httpx.Request], httpx.Response]
PRACTICE_APP = Path(__file__).parent / "practice_apps" / "flask_shop"


@pytest.fixture(autouse=True)
def own_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    home = tmp_path / "home"
    monkeypatch.setenv("PARAXYTE_HOME", str(home))
    monkeypatch.setattr(newer, "ask", lambda: None)       # no test asks PyPI
    get_settings.cache_clear()
    yield home
    get_settings.cache_clear()


@pytest.fixture
def practice(tmp_path: Path) -> Project:
    """Inside folders named like ones Paraxyte skips: only folders inside the project may be skipped."""
    root = tmp_path / "build" / "tests" / "shop"
    shutil.copytree(PRACTICE_APP, root)
    return Project("shop", root.resolve())


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], None]:
    """Sends every request to the given function in place of GitHub."""
    real = httpx.Client

    def use(handler: Handler) -> None:
        transport = httpx.MockTransport(handler)
        monkeypatch.setattr(httpx, "Client", lambda **kw: real(transport=transport, **kw))

    return use
