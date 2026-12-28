"""The explainer kind: says what a finding means and how to fix it."""
from __future__ import annotations

from abc import abstractmethod
from typing import ClassVar

from paraxyte.plugins import Plugin
from paraxyte.schemas import Explanation, Finding


class Explainer(Plugin):
    """A new explainer only has to write `explain()`."""

    kind = "explainer"
    registry: ClassVar = {}

    @abstractmethod
    def explain(self, finding: Finding, snippet: str) -> Explanation:
        """`snippet` is empty when the code must not be shown."""
