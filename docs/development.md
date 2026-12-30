# Development

```bash
git clone https://github.com/Haashiraaa/paraxyte && cd paraxyte
python3 -m venv .venv && . .venv/bin/activate      # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
ruff check . && pyright && pytest -q -n auto
```

The test of our own rules is skipped until you have run `paraxyte setup tools`, and the Docker tests when Docker is not
running. CI runs our own rules every time.

## Pull requests

Every push runs CI (`.github/workflows/ci.yml`) on Linux and Windows, only when code changed. `ci-ok` is the one check to
require on `main`.

Pull requests are squash-merged with a Conventional Commits title (`feat: ...`, `fix: ...`, `docs: ...`), and release-please
turns those into the changelog, version and tags. See [Releasing](releasing.md).

A change to a command, a setting or a message also changes the page in `docs/` that shows it. The README is shown on PyPI
too, so its links must be full addresses.

## A new rule

The mistakes in `tests/practice_apps` are there on purpose. A new rule in `paraxyte/rules` needs a new mistake there, and a
line for it in that app's `expected.toml`.

## Layout

```
paraxyte/
  plugins.py     the base every plug-in builds on (registry by name, settings)
  app.py         starts a check, for the terminal and for Claude
  engine/        the core: runs the scanners, merges what they find, tries a fix on a copy
  sources/       local.py, github.py                 scanners/    opengrep, bandit, ruff, osv, gitleaks
  probes/        encryption, headers, exposed, secrets, software, design
  inspectors/    ssh, accounts, firewall, ports, updates, files, postgres
  sandboxes/     docker.py, computer.py
  explainers/    standard.py, its words in standard.toml
  reporters/     terminal.py, browser.py, scene.py, and the page in templates/ (scene.js draws the 3D picture)
  rules/         our own rules for Opengrep
  programs/      which scanners to download, and their fingerprints
  servers/       visits a site, remembers which ones are yours, and logs in to a server (look.sh is what it asks there)
  browser/       opens a page and measures it, with axe-core
  accounts/      the GitHub sign-in
  connector/     server.py what Claude may ask, answer.py what it gets, desktop.py adds it to the app
  config/        settings.py, config_file.py, env_file.py
  exceptions/    errors.py: every custom error
  schemas.py     every settings model and shared data type
  languages.py   which languages a project uses
  newer.py       asks PyPI if a newer Paraxyte can read a language
  own.py         loads the scanners that people wrote for themselves
  wording.py     sentences that every reporter uses
  scripts/       cli.py and check.py, and setup/ with one file for each `paraxyte setup ...`
tests/           laid out like the package, with practice_apps/ to find mistakes in
docs/            using/ for people who use it, images/, the rest for everyone
```

The core never knows which plug-in it talks to. See [Plug-ins](plug-ins.md).
