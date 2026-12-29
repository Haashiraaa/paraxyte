# Settings

Everything works without them. They go in `~/.paraxyte/config.toml`, and are never read from the project being checked.

```toml
budget = "some"             # free (the default), some or flexible
scan_timeout = 300          # seconds for each scanner

[[scanners]]                # name the ones you want; leave this out to use them all
name = "gitleaks"
settings = { program = "/opt/gitleaks/gitleaks" }      # only to use a copy of your own

[sandbox]                   # where tests run when a fix is tried
name = "docker"
settings = { image = "python:3.13-slim" }              # the Python version your tests need
```

`paraxyte setup sandbox computer` changes the last one for you. See [Trying fixes](fixes.md).

Single lines, such as `budget`, go above the first line with brackets.

## Where everything is

| In `~/.paraxyte` | What it is |
|---|---|
| `config.toml` | the settings above |
| `.env` | your GitHub connection. Keep it to yourself |
| `sites.txt` | the sites you said are yours |
| `plugins/` | [scanners of your own](../plug-ins.md#a-scanner-just-for-you) |
| `reports/` | every report |
| `tools/` | the downloaded scanners |
| `tests/` | packages kept for trying fixes without Docker |
| `logs/` | what went wrong, for when you need help |

Set `PARAXYTE_HOME` to move the whole folder. The names in `.env` are in [.env.example](../../.env.example).
