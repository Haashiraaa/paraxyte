"""Works out what a project needs and how its tests are started. Only reads files."""
from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from paraxyte.exceptions.errors import SandboxFailed

EXTRAS = ("test", "tests", "testing", "dev")
LISTS = ("requirements.txt", *(f"requirements-{extra}.txt" for extra in EXTRAS))


def needs(root: Path) -> list[str]:
    """The packages to install, one on each line, as pip reads them."""
    lines = [line for name in LISTS for line in read_list(root / name)]
    return [*lines, *from_pyproject(root / "pyproject.toml"), "pytest"]


def read_list(path: Path) -> list[str]:
    """Lines that name packages. Options, such as another list or a folder, are not followed."""
    if not path.is_file():
        return []
    lines = [line.split(" #")[0].strip() for line in path.read_text(encoding="utf-8").splitlines()]
    if any(line.endswith("\\") for line in lines):
        raise SandboxFailed(f"{path.name} is spread over several lines in a way that is not supported yet.")
    return [line for line in lines if line and not line.startswith(("#", "-", ".", "/"))]


def from_pyproject(path: Path) -> list[str]:
    if not path.is_file():
        return []
    try:
        config: dict[str, Any] = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise SandboxFailed("pyproject.toml has a mistake in it.") from exc
    project, groups = config.get("project", {}), config.get("dependency-groups", {})
    extras = {**project.get("optional-dependencies", {}), **groups}
    chosen = [line for name in EXTRAS for line in extras.get(name, [])]
    return [line for line in (*project.get("dependencies", []), *chosen) if isinstance(line, str)]


def test_command(root: Path) -> list[str] | None:
    """None when the project has no tests."""
    if not any(is_test(path.name) for path in root.rglob("*.py")):
        return None
    if (root / "manage.py").is_file() and not uses_pytest(root):
        return ["python", "manage.py", "test"]
    return ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]


def is_test(name: str) -> bool:
    return name == "tests.py" or name.startswith("test_") or name.endswith("_test.py")


def uses_pytest(root: Path) -> bool:
    return any("pytest" in line for line in needs(root)[:-1]) or (root / "pytest.ini").is_file()
