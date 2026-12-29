<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Haashiraaa/paraxyte/main/docs/images/logo-dark.svg">
  <img src="https://raw.githubusercontent.com/Haashiraaa/paraxyte/main/docs/images/logo.svg" width="72" alt="">
</picture>

# Paraxyte

Checks a Python web project before it goes live, and the server it runs on. It looks for security holes, bugs and
slow code, explains each one in plain words, and says how to fix it for free. It never changes the project. Checking
it never runs its code.

```bash
pipx install paraxyte
paraxyte setup tools        # downloads three of the five scanners, once
paraxyte check ../shop
```

New to this? The [install guide](https://github.com/Haashiraaa/paraxyte/blob/main/docs/install.md) goes step by step, for Windows, Linux and macOS. The other
pages are in [docs](https://github.com/Haashiraaa/paraxyte/blob/main/docs/README.md).

You get a summary in the terminal and a full report in the browser: a radar of every problem, the file each one is in,
and how to fix it. Pick a dot, a line or a title to see more. The page runs no scripts and works offline. Reports are saved in `~/.paraxyte/reports`,
outside the project, so they are never committed by accident.

## Commands

| Command | What it does |
|---|---|
| `paraxyte check [folder]` | Checks a project (this folder if you name none) and opens the report |
| `paraxyte check --github` | Lets you pick one of your GitHub repositories and a budget, and checks it |
| `paraxyte check --github owner/name` | Checks that repository: any public one, or a private one of yours |
| `paraxyte setup github` | Connects to GitHub, for the list and for private repositories, see below |
| `paraxyte check --server shop.com` | Looks at a running site from the outside, see below |
| `paraxyte check --budget some` | Also shows fixes that cost money: `free` (default), `some` or `flexible` |
| `paraxyte check --no-open` | Saves the report without opening the browser |
| `paraxyte setup server shop.com` | Shows how to prove that a site is yours |
| `paraxyte setup browser` | Downloads a small browser, for the design checks |
| `paraxyte setup claude` | Connects Paraxyte to Claude, see below |
| `paraxyte setup tools` | Shows which scanners are ready, and downloads the missing ones |

A repository from GitHub is downloaded to a temporary folder, which is deleted when the check is over. Only its default
branch is checked.

## Connecting to GitHub

`paraxyte setup github` asks which way you want. Any public repository works without either.

- **Sign in with the browser.** Paraxyte shows a short code. You type it on github.com, approve, and choose which
  repositories it may read. It lasts for as long as you use it at least once every six months.
- **Paste a token.** You make a token on GitHub for the repositories you choose, with Contents set to read-only.

| Command | What it does |
|---|---|
| `paraxyte setup github --rotate` | Connects again, or in the other way |
| `paraxyte setup github --repositories` | Changes which ones Paraxyte may read (browser sign-in) |
| `paraxyte setup github --disconnect` | Forgets the connection |

The browser way can only read. What a token can do is up to you, so give it no more than that. Both are saved in
`~/.paraxyte/.env`, which only you can open, and are sent to nobody but GitHub.

## A running site

`paraxyte check --server shop.com` looks at a site the way a visitor could. It never tries to break in, sends no forms
and changes nothing. On your own computer, use an address like `http://localhost:8000`.

| Check | Looks for |
|---|---|
| encryption | No encryption, a bad or ending certificate, TLS 1.0 and 1.1, pages that also work without `https://` |
| headers | Missing browser protections, cookies without `Secure` or `HttpOnly`, version numbers |
| exposed | `.env`, `.git`, database files and debug pages that [anyone can open](https://github.com/Haashiraaa/paraxyte/blob/main/paraxyte/probes/exposed.toml) |
| design | Text that is hard to read, missing labels, a page too wide for a phone, broken pictures, script errors, a jumble of fonts, sizes or colors |

The exposed check asks for private files by name, so it only runs on a site that you have shown to be yours.
`paraxyte setup server shop.com` gives you a line to put on the site. The others only open the home page. What is in
an exposed file is never shown or saved. Your own computer needs no proof.

The design check opens the page in a real browser, so it needs two more things, once:

```bash
pipx install --force "paraxyte[design]"
paraxyte setup browser      # not needed if you have Chrome, Edge or Chromium
```

Everything it looks for is in [docs/checks.md](https://github.com/Haashiraaa/paraxyte/blob/main/docs/checks.md). Without a browser the other checks still run.

Only the home page is looked at, and no list of known holes in server programs is used yet.

## With Claude

Run `paraxyte setup claude` once, then ask Claude something like "check my shop project with Paraxyte". Claude explains
the results and can help you fix them, on your own Claude plan. It works in the desktop app and in Claude Code.

What Claude gets is the report: each problem, the one line of code it is about, and the advice. Lines that hold a
secret are left out. The scanners run on your computer. Claude asks before it uses the connector, unless you told it
not to.

### Fixes that are tried first

Ask Claude to fix something "and test it with Paraxyte". Claude writes the fix, and Paraxyte tries it on a copy:

1. It scans the project before and after the change. Is the problem gone, and is there anything new?
2. It runs the project's own tests on both copies. `.env` files are left out of them.

A fix is only said to work when all of that went well. When the tests did not run, or the project has none, Claude
is told that the app may be broken. Your project stays as it is until you tell Claude to change it.

**Docker is optional.** Only step 2 uses it, and everything else in Paraxyte works without it. Choose where tests run:

| Command | Where tests run |
|---|---|
| `paraxyte setup sandbox docker` | The default. In [Docker](https://docs.docker.com/get-docker/), with no internet and none of your files or keys |
| `paraxyte setup sandbox computer` | On your computer, in a temporary folder. No Docker needed, but the tests can reach your files and the internet, so only use it for projects you trust |

Tests are found when they run with `pytest` or `python manage.py test`, and need no database server. Packages come from
`requirements.txt`, `requirements-dev.txt` and the like, or `pyproject.toml`. They are downloaded once and kept for the
next time, in a Docker image named `paraxyte-tests` or in `~/.paraxyte/tests`.

## What it checks with

| Scanner | Looks for | Comes with |
|---|---|---|
| Opengrep, with [our own rules](https://github.com/Haashiraaa/paraxyte/blob/main/paraxyte/rules) | Holes and slow queries in Flask, Django and FastAPI apps | `setup tools` |
| Bandit | Security holes in Python | `pip install` |
| Ruff | Bugs and slow code | `pip install` |
| OSV-Scanner | Packages with known security holes | `setup tools` |
| Gitleaks | Passwords and keys left in files | `setup tools` |

Three scanners are separate programs, not Python packages. `paraxyte setup tools` asks first, then downloads them from
their own GitHub releases into `~/.paraxyte/tools`. Each is one fixed version, and is only installed when its fingerprint
matches the one in [downloads.toml](https://github.com/Haashiraaa/paraxyte/blob/main/paraxyte/programs/downloads.toml). To use a copy of your own, see Settings.

When a scanner is missing or fails, the others still run, and the report says what was not checked.

OSV-Scanner sends the names and versions of the project's packages to osv.dev and deps.dev, both run by Google. Nothing else about your code leaves
the computer.

Packages are read from `requirements.txt`, a lock file, or the `[project]` table of `pyproject.toml`. When no exact
version is given, the newest one is checked if it can be worked out. Packages that could not be checked are named in the
report. Lists in `setup.py`, or made for Poetry without its lock file, cannot be read.

## What it does not do yet

- It reads code. It does not attack a running app, break into a server or test how many users it can take.
- The fixes in a report are ready-written advice. Only the ones you try through Claude are tested on your code.
- Folders such as `venv`, `node_modules`, `build` and `dist` are left out. So are `tests` folders, for Bandit and
  Opengrep, and anything listed in a project's `.gitignore` (Ruff) or `.gitleaksignore`.
- Lines marked `# nosec`, `# noqa`, `# nosemgrep` or `gitleaks:allow` are not reported.

## Settings

Optional, in `~/.paraxyte/config.toml`. They are never read from the project being checked.

```toml
budget = "some"
scan_timeout = 300          # seconds for each scanner

[[scanners]]                # name the ones you want; leave this out to use them all
name = "gitleaks"
settings = { program = "/opt/gitleaks/gitleaks" }

[sandbox]                   # the Python version your tests need
name = "docker"
settings = { image = "python:3.13-slim" }
```

Secrets go in `.env` in the same folder, see [.env.example](https://github.com/Haashiraaa/paraxyte/blob/main/.env.example). `PARAXYTE_HOME` moves the whole folder.

## How it is built

A small core and six kinds of plug-ins. The terminal command and the Claude connector
(`paraxyte/connector/`) both start a check through `paraxyte/app.py`. The core (`paraxyte/engine/`) never knows which plug-in it talks to.

| Kind | Job | Folder |
|---|---|---|
| source | Gets the project | `paraxyte/sources/` |
| probe | Looks at a running server | `paraxyte/probes/` |
| scanner | Finds problems | `paraxyte/scanners/` |
| sandbox | Runs a project's own tests on a copy | `paraxyte/sandboxes/` |
| explainer | Says what a problem means and how to fix it | `paraxyte/explainers/` |
| reporter | Shows the report | `paraxyte/reporters/` |

To add one, write a file in the kind's folder, with a class that sets `name` and writes the one method its
`base.py` asks for. Then import it in that folder's `__init__.py`.

The mistakes in `tests/practice_apps` are there on purpose. A new rule needs a new mistake there, and a line for it
in that app's `expected.toml`.

## Working on it

```bash
pip install -e ".[dev]"
ruff check . && pyright && pytest -q -n auto
```

The test of our own rules is skipped until you have run `paraxyte setup tools`. CI always runs it.
The tests of the sandbox are skipped when Docker is not running. Releases: [docs/releasing.md](https://github.com/Haashiraaa/paraxyte/blob/main/docs/releasing.md).

## License

[Apache-2.0](https://github.com/Haashiraaa/paraxyte/blob/main/LICENSE). Copyright 2026 Haashiraaa. The two fonts in `paraxyte/reporters/fonts` are under the SIL Open Font
License, which is next to them.
The accessibility checker axe-core, in `paraxyte/browser`, is included under the MPL-2.0.
