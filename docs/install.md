# Installing Paraxyte

You need Python 3.11 or newer. [pipx](https://pipx.pypa.io) keeps Paraxyte apart from your projects' packages, so the two
can never disturb each other.

## 1. Get pipx

| System | Command |
|---|---|
| Arch Linux, also in WSL | `sudo pacman -S python-pipx` |
| Ubuntu or Debian, also in WSL | `sudo apt install pipx` |
| macOS, with Homebrew | `brew install pipx` |
| Windows | `py -m pip install --user pipx` |

Then run `pipx ensurepath` (on Windows `py -m pipx ensurepath`) and open a new terminal.

## 2. Install Paraxyte

```bash
pipx install paraxyte
paraxyte setup tools        # downloads three of the five scanners, after asking
paraxyte check ../shop      # the folder of a project
```

This takes about 110 MB, and the three scanners come on top. If your projects live in WSL, install it there too.

## 3. Only if you want them

| For | Run |
|---|---|
| Your GitHub repositories, also private ones | `paraxyte setup github` |
| Claude explaining the results and testing fixes | `paraxyte setup claude` |
| Design and accessibility checks of a site | `pipx install --force "paraxyte[design]"`, then `paraxyte setup browser` |
| Checking your own site for exposed files | `paraxyte setup server shop.com` |

The design checks need about 130 MB more, and the browser about 100 MB to download. Skip `paraxyte setup browser` if you
have Chrome, Edge or Chromium on the same system. Chrome on Windows does not count for WSL.

## Updating and removing

```bash
pipx upgrade paraxyte
paraxyte setup tools        # a new version may use newer scanners
```

`pipx uninstall paraxyte` removes the program. Your settings, saved sign-ins, reports and scanners are in `~/.paraxyte`.
Delete that folder too if you want nothing left. To end the connection on GitHub's side, see
`paraxyte setup github --disconnect` first.

## When something goes wrong

| What you see | What to do |
|---|---|
| `paraxyte: command not found` | Run `pipx ensurepath`, then open a new terminal |
| `externally-managed-environment` | You used `pip`. Use `pipx` as above |
| `Checks did not run` in a report | It names the reason, usually a missing scanner. Run `paraxyte setup tools` |
| No browser could be started, on Linux | A system library is missing. Install Chromium with your package manager, such as `sudo pacman -S chromium`, which brings them along |
| The browser does not open from WSL | Copy the address that Paraxyte shows into your browser |
| Something unexpected | Look in `~/.paraxyte/logs`, then [open an issue](https://github.com/Haashiraaa/paraxyte/issues). Take out anything private first |

## From the source code

To change Paraxyte itself:

```bash
git clone https://github.com/Haashiraaa/paraxyte.git
cd paraxyte
python -m venv .venv
source .venv/bin/activate       # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```
