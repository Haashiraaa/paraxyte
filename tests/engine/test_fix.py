"""Fixes tried on a copy, with real scanners. Only the sandbox is not real here."""
from __future__ import annotations

from pathlib import Path

import pytest

from paraxyte.engine.copy import apply, copy_project
from paraxyte.engine.fix import State, compare, try_fix
from paraxyte.exceptions.errors import ChangeRefused, SandboxMissing
from paraxyte.sandboxes.base import Sandbox
from paraxyte.scanners.bandit import Bandit
from paraxyte.schemas import Change, FixResult, Project, Skipped, TestRun
from paraxyte.wording import fix_verdict
from tests.fakes import finding

HASH = "hashlib.md5(password.encode()).hexdigest()"
SAFE = Change(file="shop.py", old=HASH, new="generate_password_hash(password)")


class Tests(Sandbox):
    """Answers with whether the named text is in the copy, as a project's own test would."""

    __test__ = False
    name = "test-only"

    def __init__(self, passes_with: str = "", missing: bool = False):
        super().__init__()
        self.passes_with, self.missing = passes_with, missing

    def run_tests(self, root: Path, timeout: int) -> TestRun:
        if self.missing:
            raise SandboxMissing("Docker is not running.")
        return TestRun(self.passes_with in (root / "shop.py").read_text(), "")


def attempt(project: Project, change: Change, sandbox: Sandbox | None = None) -> FixResult:
    return try_fix(project, [change], [Bandit()], sandbox or Tests(), 60)


def test_a_good_fix(practice: Project):
    before = (practice.root / "shop.py").read_text()
    result = attempt(practice, SAFE)
    assert result.works
    assert [finding.topic for finding in result.solved] == ["weak-crypto"]
    assert (practice.root / "shop.py").read_text() == before


def test_a_fix_that_changes_nothing_that_matters(practice: Project):
    result = attempt(practice, Change(file="shop.py", old=HASH, new=HASH + "  # safe now"))
    assert not result.works
    assert "weak-crypto" in [finding.topic for finding in result.left]
    assert "does not solve" in fix_verdict(result)


def test_a_fix_that_brings_a_new_problem(practice: Project):
    result = attempt(practice, Change(file="shop.py", old=HASH, new="str(eval(password))"))
    assert not result.works
    assert "1 new problem" in fix_verdict(result)


def test_a_new_problem_does_not_hide_failing_tests(practice: Project):
    result = attempt(practice, Change(file="shop.py", old=HASH, new="str(eval(password))"), Tests(passes_with=HASH))
    assert "1 new problem" in fix_verdict(result)
    assert "tests fail too" in fix_verdict(result)


def test_a_fix_that_breaks_the_app(practice: Project):
    result = attempt(practice, SAFE, Tests(passes_with=HASH))
    assert not result.works
    assert "breaks something" in fix_verdict(result)


def test_without_docker_a_fix_is_not_called_working(practice: Project):
    result = attempt(practice, SAFE, Tests(missing=True))
    assert not result.works
    assert "no tests ran" in fix_verdict(result)
    assert result.tests_after.detail == "Docker is not running."


@pytest.mark.parametrize(("change", "reason"), [
    (Change(file="../../../../etc/passwd", old="root", new=""), "outside"),
    (Change(file="nothing.py", old="a", new="b"), "not in the project"),
    (Change(file="shop.py", old="import", new="b"), "exactly once"),
    (Change(file="shop.py", old="", new="b"), "exactly once"),
])
def test_changes_that_are_refused(practice: Project, change: Change, reason: str):
    with pytest.raises(ChangeRefused, match=reason):
        apply([change], practice.root)


def test_secrets_and_links_are_not_copied(practice: Project, tmp_path: Path):
    for name in (".env", ".env.local", ".env.example"):
        (practice.root / name).write_text("KEY=1")
    (tmp_path / "private.txt").write_text("private")
    try:
        (practice.root / "link.txt").symlink_to(tmp_path / "private.txt")
    except OSError:
        pass        # Windows only lets some users make links
    copy = copy_project(practice.root, tmp_path / "copy")
    assert {path.name for path in copy.iterdir()} & {".env", ".env.local", "link.txt"} == set()
    assert (copy / ".env.example").exists()


def test_windows_line_endings_are_kept(tmp_path: Path):
    (tmp_path / "a.py").write_bytes(b"a = 1\r\nb = 2\r\n")
    apply([Change(file="a.py", old="a = 1\nb = 2", new="a = 1\nb = 3")], tmp_path.resolve())
    assert (tmp_path / "a.py").read_bytes() == b"a = 1\r\nb = 3\r\n"


def test_a_scanner_that_ran_once_is_not_compared():
    """Otherwise a scanner that stops working would look like a fix."""
    ran, not_run = TestRun(True, ""), Skipped("bandit", "bugs", "no internet")
    found = finding(scanner="bandit")
    result = compare(State([found], [], ran), State([], [not_run], ran))
    assert (result.solved, result.works, result.skipped) == ([], False, [not_run])
    assert "1 check did not run: bugs (bandit)." in fix_verdict(result)


def test_lines_that_moved_are_not_new_problems():
    ran = TestRun(True, "")
    result = compare(
        State([finding(line=1), finding(line=9)], [], ran), State([finding(line=12)], [], ran)
    )
    assert (len(result.solved), result.added) == (1, [])
