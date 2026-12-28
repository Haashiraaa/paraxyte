"""The connector, used the way Claude uses it."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

import pytest
from mcp import Client, StdioServerParameters

from paraxyte.connector.desktop import COMMAND
from paraxyte.connector.server import server
from paraxyte.exceptions.errors import SourceError
from paraxyte.schemas import Project, ProjectChoice
from paraxyte.sources.github import Github


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PARAXYTE_SCANNERS", '[{"name": "bandit"}, {"name": "gitleaks", "settings": {"program": "/no"}}]')


def ask(tool: str, where: Any = server, **values: str) -> Any:
    async def call() -> Any:
        async with Client(where) as claude:
            return await claude.call_tool(tool, values)

    return asyncio.run(call())


def test_started_as_a_program_inside_an_untrusted_project(practice: Project, own_home: Path):
    (practice.root / "paraxyte").mkdir()
    (practice.root / "paraxyte" / "__init__.py").write_text("raise SystemExit('planted')")
    program = StdioServerParameters(
        command=COMMAND[0], args=COMMAND[1:], cwd=str(practice.root), env=dict(os.environ)
    )
    answer = ask("check_folder", program, folder=str(practice.root)).structured_content
    assert answer["verdict"].startswith("Not ready to go live")
    assert answer["checks_that_ran"] == ["bandit"]
    assert "gitleaks" in answer["checks_that_did_not_run"][0]
    assert Path(answer["full_report"]).is_relative_to(own_home)


def test_every_tool_says_it_only_reads():
    async def tools() -> Any:
        async with Client(server) as claude:
            return (await claude.list_tools()).tools

    found = asyncio.run(tools())
    assert {tool.name for tool in found} == {"check_folder", "check_github", "list_github"}
    assert all(tool.annotations and tool.annotations.read_only_hint for tool in found)


def test_a_relative_folder_is_refused():
    answer = ask("check_folder", folder="shop")
    assert answer.is_error and "full path" in answer.content[0].text


def test_errors_reach_claude_in_plain_words(monkeypatch: pytest.MonkeyPatch):
    def refuse(self: Github) -> list[ProjectChoice]:
        raise SourceError("run `paraxyte setup github`")

    monkeypatch.setattr(Github, "choices", refuse)
    answer = ask("list_github")
    assert answer.is_error and "paraxyte setup github" in answer.content[0].text


def test_list_github(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(Github, "choices", lambda self: [ProjectChoice("me/shop", "Python, private")])
    assert ask("list_github").structured_content == {"result": ["me/shop (Python, private)"]}
