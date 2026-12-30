# Troubleshooting

Start with this one. It says which scanners are ready:

```bash
paraxyte setup tools
```

## Installing

**`paraxyte: command not found`**: run `pipx ensurepath`, then open a new terminal.

**It asks for `paraxyte[design]` again after you installed it**: you have two copies of Paraxyte, and the other one is
running. `which paraxyte` (on Windows `where paraxyte`) shows which. If your prompt starts with `(venv)`, run `deactivate`
to use the one from `pipx`.

**`externally-managed-environment`**: you used `pip`. Use `pipx`, as in [Step 1](1-install.md).

## Checking

**`Not checked: ...`**: the line says why. Most often a scanner is missing: run `paraxyte setup tools`.

**`it took longer than 300 seconds`**: the project is large. Set a higher `scan_timeout` in the [settings](settings.md).

**It reports something that is not a problem**: mark the line, see [what is left out](code.md#what-is-left-out).

**The report does not open from WSL**: copy the address that Paraxyte shows into your browser.

## Design checks

**No browser could be started. It needs lib...**: a system library is missing, which is common on Linux and WSL. Install
Chromium with your package manager, such as `sudo pacman -S chromium`, which brings it along.

## Servers

**Could not log in**: try `ssh` with the same name first. Paraxyte uses the same program, keys and settings.

**It needs sudo**: run the check in a terminal and give your password on the server when it asks.

## Claude

**The Claude desktop app was not found**: open the app once, so that it makes its settings folder, and run
`paraxyte setup claude` again. In WSL this needs Paraxyte 0.19 or newer, and Windows programs must be allowed to start
from WSL, which is the default.

**The app does not list `paraxyte`** under Settings, Desktop app, Local MCP servers: the app was open and wrote its old
settings back. Closing the window is not enough, because it keeps running. Run `paraxyte setup claude` again and let it
close Claude for you.

## Trying fixes

**Docker is missing or not running**: you can do without it: `paraxyte setup sandbox computer`. Read
[Without Docker](fixes.md#without-docker) first.

**No tests ran, or they fail on both copies**: see [what does not work yet](fixes.md#what-does-not-work-yet).

## Still stuck?

Look in `~/.paraxyte/logs`, then [open an issue](https://github.com/Haashiraaa/paraxyte/issues) with the command you ran and
what it printed. Issues are public: take out passwords, addresses and private code first.
