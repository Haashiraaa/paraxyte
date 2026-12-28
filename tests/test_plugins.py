from __future__ import annotations

import pytest

from paraxyte.exceptions.errors import PluginDefinitionError, UnknownPlugin
from paraxyte.scanners.base import Scanner
from tests.fakes import Finds


def test_unknown_name_lists_the_known_ones():
    with pytest.raises(UnknownPlugin, match="ruff"):
        Scanner.get("nope")


@pytest.mark.parametrize("body", [{}, {"name": "test-finds"}])
def test_a_plugin_needs_a_name_of_its_own(body: dict[str, str]):
    with pytest.raises(PluginDefinitionError):
        type("Copy", (Finds,), body)
