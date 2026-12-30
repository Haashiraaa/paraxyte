# Plug-ins

Every part of Paraxyte that you may want to swap is a plug-in, picked by name in the [settings](using/settings.md).

| Kind | What it does | Built in | You write |
|---|---|---|---|
| [source](../paraxyte/sources/base.py) | gets the project | `local`, `github` | `fetch()` |
| [scanner](../paraxyte/scanners/base.py) | finds problems in code | `opengrep`, `bandit`, `ruff`, `osv`, `gitleaks` | `scan()` |
| [probe](../paraxyte/probes/base.py) | looks at a running site | `encryption`, `headers`, `exposed`, `secrets`, `software`, `design` | `look()` |
| [inspector](../paraxyte/inspectors/base.py) | judges a server from the inside | `ssh`, `accounts`, `firewall`, `ports`, `updates`, `files`, `postgres` | `inspect()` |
| [sandbox](../paraxyte/sandboxes/base.py) | runs a project's own tests on a copy | `docker`, `computer` | `run_tests()` |
| [explainer](../paraxyte/explainers/base.py) | says what a problem means and how to fix it | `standard` | `explain()` |
| [reporter](../paraxyte/reporters/base.py) | shows the report | `terminal`, `browser` | `show()` |

There are two ways to add one: a scanner in your own folder, just for you, or any kind in Paraxyte itself, for everyone.

## A scanner just for you

This starts one for a language that Paraxyte can't read yet:

```bash
paraxyte setup plugin go
```

It makes `~/.paraxyte/plugins/go.py`, which every `paraxyte check` uses from then on. It works right away, but it only finds
notes such as `FIXME`. Open the file and add lines to `RULES`:

```python
RULES = [
    (r"\b(TODO|FIXME)\b", "This is not finished", Severity.LOW, "Finish it, or take the note out."),
    (r"InsecureSkipVerify:\s*true", "Certificates are not checked", Severity.HIGH, "Take this setting out."),
]
```

- `languages` says whose files it reads. Without such files in a project, it does not run.
- When a good checker for the language exists, run that instead. [ruff.py](../paraxyte/scanners/ruff.py) shows how.
- If you name `scanners` in your [settings](using/settings.md), name yours there too.
- Only scanners can be added this way for now. Paraxyte never loads one from the project being checked.
- With [Claude](using/claude.md), restart Claude after you change the file.

Does it find useful things? [Add it to Paraxyte](development.md), so that everyone has it.

## One for everyone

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
- A scanner that reads only some languages names them in `languages`, as they are called in
  [languages.py](../paraxyte/languages.py). For a new language, also add a keyword such as `checks-go` to `pyproject.toml`:
  that is how older versions know that a newer one can read it.
- Plug-ins never import each other.
- A probe may send what a visitor's browser could send. One that asks for more than the home page first calls `need_yes()`.
- An inspector runs nothing on the server. What it needs is asked in [look.sh](../paraxyte/servers/look.sh), which may only
  read.
- The words of the `standard` explainer are in [standard.toml](../paraxyte/explainers/standard.toml), found by the topic of a
  finding (`unfinished` above).
