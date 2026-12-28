"""Ready-written explanations, one for each topic. Free, works offline, and sends nothing anywhere."""
from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

from paraxyte.explainers.base import Explainer
from paraxyte.schemas import Explanation, Finding

TEXTS = Path(__file__).parent / "standard.toml"


@lru_cache
def load_texts() -> dict[str, dict[str, str]]:
    return tomllib.loads(TEXTS.read_text(encoding="utf-8"))


class Standard(Explainer):
    name = "standard"

    def explain(self, finding: Finding, snippet: str) -> Explanation:
        texts = load_texts()
        text = texts.get(finding.topic.split(":")[0]) or texts[finding.category.value]
        return Explanation(**{**text, "fix": finding.advice or text["fix"]})
