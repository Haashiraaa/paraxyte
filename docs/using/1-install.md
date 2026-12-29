# Step 1: Install

At the end of this page Paraxyte and its scanners are ready.

## Get pipx

[pipx](https://pipx.pypa.io) keeps Paraxyte apart from your projects' packages, so the two can never disturb each other.

| System | Command |
|---|---|
| Arch Linux, also in WSL | `sudo pacman -S python-pipx` |
| Ubuntu or Debian, also in WSL | `sudo apt install pipx` |
| macOS, with Homebrew | `brew install pipx` |
| Windows | `py -m pip install --user pipx` |

Then run `pipx ensurepath` (on Windows `py -m pipx ensurepath`) and open a new terminal.

If your projects live in WSL, install Paraxyte there too.

## Install Paraxyte

```bash
pipx install paraxyte
```

## Get the scanners

Two of the five came along. The other three are separate programs:

```bash
paraxyte setup tools
```

It says what it will download and asks first. Each one comes from its own GitHub releases, and is only installed when its
fingerprint matches the one in [downloads.toml](../../paraxyte/programs/downloads.toml).

## Check that it works

Run `paraxyte setup tools` again. You should see:

```
opengrep  ready     holes and slow queries in web frameworks
bandit    ready     security holes in Python
ruff      ready     bugs and slow code
osv       ready     packages with known security holes
gitleaks  ready     passwords and keys left in files
```

**Next: [Step 2, First check](2-first-check.md)**
