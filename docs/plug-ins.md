# Plug-ins

Every part of Paraxyte that you may want to swap is a plug-in, picked by name in the [settings](using/settings.md).

| Kind | What it does | Built in | You write |
|---|---|---|---|
| [source](../paraxyte/sources/base.py) | gets the project | `local`, `github` | `fetch()` |
| [scanner](../paraxyte/scanners/base.py) | finds problems in code | `opengrep`, `bandit`, `ruff`, `osv`, `gitleaks` | `scan()` |
| [probe](../paraxyte/probes/base.py) | looks at a running site | `encryption`, `headers`, `exposed`, `secrets`, `design` | `look()` |
| [sandbox](../paraxyte/sandboxes/base.py) | runs a project's own tests on a copy | `docker`, `computer` | `run_tests()` |
| [explainer](../paraxyte/explainers/base.py) | says what a problem means and how to fix it | `standard` | `explain()` |
| [reporter](../paraxyte/reporters/base.py) | shows the report | `terminal`, `browser` | `show()` |

For now a plug-in has to be added to Paraxyte itself. It can't be loaded from a file of your own yet.

## Write your own

This scanner finds notes that say something still has to be fixed. Save it as `paraxyte/scanners/notes.py`:

```python
"""Notes: FIXME left in the code."""
from __future__ import annotations

from paraxyte.scanners.base import Scanner
from paraxyte.schemas import Category, Finding, Project, Severity


class Notes(Scanner):
    name = "notes"
    checks = "unfinished work"

    def scan(self, project: Project, timeout: int) -> list[Finding]:
        return [
            Finding(self.name, "fixme", "unfinished", "This is not finished", Severity.LOW,
                    Category.BUGS, path.relative_to(project.root).as_posix(), number)
            for path in project.root.rglob("*.py")
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if "FIXME" in line
        ]
```

Import it in `paraxyte/scanners/__init__.py`, which is what registers it, and name it in `~/.paraxyte/config.toml`:

```toml
[[scanners]]
name = "notes"
```

Then try it with `paraxyte check`.

## Good to know

- A scanner or probe that fails must raise `ScanFailed`, and never return an empty list. The others still run, and the report
  says what was not checked.
- A scanner can also return a `Note`, for something to know about how it checked. It is shown, but is not a problem.
- Plug-ins never import each other.
- A probe may send what a visitor's browser could send. One that asks for more than the home page first calls `need_yes()`.
- The words of the `standard` explainer are in [standard.toml](../paraxyte/explainers/standard.toml), found by the topic of a
  finding (`unfinished` above).
