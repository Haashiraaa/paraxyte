# Check your projects with Paraxyte

## The short way

With [pipx](1-install.md#get-pipx) on your computer:

```bash
pipx install paraxyte
paraxyte setup tools
paraxyte check ../shop
```

The last one takes the folder of your project, and opens the report in your browser.

## Step by step

| Step | What you have at the end |
|---|---|
| [1. Install](1-install.md) | Paraxyte and all five scanners are ready |
| [2. First check](2-first-check.md) | a report about your project, and you know how to read it |

Then, if you want them:

| I want to... | Read |
|---|---|
| look at my running site | [Checking a site](site.md) |
| know if my server is locked down | [Checking a server from the inside](vps.md) |
| know if people can read and use my page | [Design and accessibility](design.md) |
| pick a project from GitHub, also a private one | [GitHub](github.md) |
| have the results explained in a chat | [Claude](claude.md) |
| try a fix before I use it | [Trying fixes](fixes.md) |

## What you need

- **Python 3.11.4 or newer**: `python3 --version`.
- **A project or a site to check.** It knows Python best, above all Flask, Django and FastAPI. In other languages it finds
  [less](code.md#other-languages).
- About 350 MB of disk: 110 for Paraxyte, the rest for the scanners.

Docker is not needed. Neither is an account anywhere.

## How it fits together

```
your project ──> five scanners ──────────┐
                                         ├──> one report ──> terminal and browser
your site ─────> six looks from outside ─┤         │
your server ───> seven looks inside ─────┘         │
                                                   └──> Claude (optional) ──> a fix ──> tried on a copy
```

Problems that several scanners find are shown once, the most serious first.

## Read more about one part

- [What it looks for in your code](code.md)
- [Checking a site](site.md)
- [Checking a server from the inside](vps.md)
- [Design and accessibility](design.md)
- [GitHub](github.md)
- [Claude](claude.md)
- [Trying fixes](fixes.md)
- [Settings](settings.md)
- [Updating and removing](updating.md)
- [Troubleshooting](troubleshooting.md)
