from __future__ import annotations

import re
from pathlib import Path

import pytest

from paraxyte import inspectors, probes
from paraxyte.explainers.standard import Standard, load_texts
from paraxyte.probes.exposed import load_paths
from paraxyte.scanners import bandit, ruff
from paraxyte.schemas import Category, Explanation
from tests.fakes import finding


@pytest.mark.parametrize("topic", sorted(load_texts()))
def test_every_text_is_complete(topic: str):
    text = Explanation(**load_texts()[topic])
    assert text.problem and text.risk and text.fix


def test_every_topic_a_scanner_uses_has_a_text():
    used = {*bandit.TOPICS.values(), *ruff.TOPICS.values(), "slow-pattern", "env-file", "package",
            "unchecked-package"}
    assert used <= load_texts().keys()


def test_every_topic_a_probe_uses_has_a_text():
    code = "".join(path.read_text(encoding="utf-8") for path in Path(probes.__path__[0]).glob("*.py"))
    named = re.findall(r'(?:finding\(|yield f?)"([a-z-]+)', code)
    assert len(named) > 8
    assert {*named, *(path.topic for path in load_paths())} <= load_texts().keys()


def test_every_topic_an_inspector_uses_has_a_text():
    code = "".join(path.read_text(encoding="utf-8") for path in Path(inspectors.__path__[0]).glob("*.py"))
    named = re.findall(r'finding\(\s*f?"([a-z0-9-]+)', code)
    assert len(named) > 20
    assert set(named) <= load_texts().keys()


@pytest.mark.parametrize("category", list(Category))
def test_an_unknown_topic_falls_back_to_its_category(category: Category):
    found = Standard().explain(finding(topic="new", category=category), "")
    assert found.problem == load_texts()[category.value]["problem"]


def test_the_scanner_can_know_a_better_fix():
    found = Standard().explain(finding(topic="package:flask", advice="Upgrade flask to 3.0."), "")
    assert found.fix == "Upgrade flask to 3.0."
