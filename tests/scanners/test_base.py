from __future__ import annotations

import sys
from pathlib import Path

import pytest

from paraxyte.exceptions.errors import ScanFailed
from paraxyte.scanners.base import relative, run_json


def run(code: str, tmp_path: Path, timeout: int = 20):
    return run_json([sys.executable, "-c", code], tmp_path, timeout)


def test_reads_the_answer(tmp_path: Path):
    assert run("print('[1]')", tmp_path) == [1]


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        ("print('[]'); raise SystemExit(127)", "code 127"),
        ("print('not json')", "could not be read"),
        ("import time; time.sleep(9)", "longer than 1 seconds"),
    ],
)
def test_a_failed_scan_never_looks_clean(code: str, reason: str, tmp_path: Path):
    with pytest.raises(ScanFailed, match=reason):
        run(code, tmp_path, timeout=1 if "sleep" in code else 20)


def test_a_known_exit_code_is_explained(tmp_path: Path):
    command = [sys.executable, "-c", "raise SystemExit(128)"]
    with pytest.raises(ScanFailed, match="^no packages$"):
        run_json(command, tmp_path, 20, known={128: "no packages"})


def test_relative_paths():
    root = Path("/shop")
    assert relative("/shop/a/b.py", root) == relative("a/b.py", root) == "a/b.py"
    assert relative("/etc/passwd", root) == "passwd"
