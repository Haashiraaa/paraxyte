# What it looks for in your code

```bash
paraxyte check ../shop
```

| Scanner | Looks for |
|---|---|
| Opengrep, with [our own rules](../../paraxyte/rules) | Injection, unsafe settings and slow queries in Flask, Django and FastAPI |
| Bandit | Security holes in Python |
| Ruff | Bugs and slow code |
| OSV-Scanner | Packages with known security holes |
| Gitleaks | Passwords and keys left in files |

When a scanner is missing or fails, the others still run, and the report says what was not checked.

## Other languages

Paraxyte first looks at which languages a project uses, and only runs the scanners that know them. Gitleaks and OSV-Scanner
help with every language: they find passwords, keys and packages with holes. The other three only know Python for now.

A language that no scanner knows is named in the report, with what you can do about it:

```
No serious issues found, but not everything was checked.
Not checked for mistakes: Go (12 files).

No version of Paraxyte checks Go yet, but you can add a scanner of your own. Start one with: paraxyte setup plugin go
```

When a newer Paraxyte can check it, the report says that instead. See [Plug-ins](../plug-ins.md#a-scanner-just-for-you) for
adding your own. HTML, CSS, SQL and settings files are not counted as languages.

## Packages

They are read from `requirements.txt`, a lock file, or the `[project]` table of `pyproject.toml`. When a list only
gives a range, such as `mcp>=2.4,<3`, the newest version in that range is checked, because that is what installing the project
now would bring. The report says which version that was. **An older version on your server can have holes that this
misses.** A lock file has the exact versions.

Packages that could not be checked, such as private ones, are named in the report. When the versions in a list do not go
together, the packages that they bring along are not checked.

Lists in `setup.py`, or made for Poetry without its lock file, can't be read.

## What is left out

- Folders such as `venv`, `node_modules`, `build` and `dist`.
- Problems in `tests` and `test` folders, because tests do not run on your server. The report says how many there were.
  Passwords and keys that Gitleaks finds there still count.
- Anything in the project's `.gitignore` (Ruff) or `.gitleaksignore` (Gitleaks).
- Lines marked `# nosec`, `# noqa`, `# nosemgrep` or `gitleaks:allow`. Use these for a problem that is not one.

## When it is wrong

The scanners look for patterns, and don't know what your code is for. So some of what they report is no problem. Read the
line first, start with critical and high, and mark a line that is fine as above. [Claude](claude.md) can read the code
around it and tell you which ones matter.

A password in Python code is high when it has both letters and digits, as real ones do. Any other text that is only named like
a password is low, and so are the ones in test files.

## What it can't see

It reads the code. It does not attack the running app, and does not test how many users it can take. Mistakes in what your
app is meant to do, such as a customer who can see the orders of another, are mostly invisible to it.
