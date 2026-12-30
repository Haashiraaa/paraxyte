<img src="https://raw.githubusercontent.com/Haashiraaa/paraxyte/main/docs/images/paraxyte.png" width="96" height="96" alt="The Paraxyte logo: a small bug between two braces">

# Paraxyte

[![PyPI version](https://img.shields.io/pypi/v/paraxyte.svg)](https://pypi.org/project/paraxyte/)
[![CI](https://github.com/Haashiraaa/paraxyte/actions/workflows/ci.yml/badge.svg)](https://github.com/Haashiraaa/paraxyte/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/paraxyte.svg)](https://github.com/Haashiraaa/paraxyte/blob/main/LICENSE)

**You are about to put your work out there. Find the holes before someone else does.**

Paraxyte checks your code, the packages it uses, your running site and the server under it. It explains each problem in plain words and says how
to fix it, for free if that is your budget.

## What you get

![A Paraxyte report: every problem in a list, the files in 3D with the chosen line lit up, and how to fix it](https://raw.githubusercontent.com/Haashiraaa/paraxyte/main/docs/images/report.png)

**One report for everything.** Five scanners look for security holes, bugs, slow code, packages with known holes, and
passwords left in files. The short version is in your terminal, the full one opens in your browser:

```
Not ready to go live. Fix 11 critical issues first.

critical  Text from a visitor is put straight into a database query
          shop.py, line 22
high      requests 2.19.0 has 5 known security holes
          requirements.txt
high      The database is asked once for every item in a loop
          shop.py, line 50
```

**A look at your running site**, the way a visitor sees it: encryption, old server software, private files that anyone can
open, and whether people can read and use the page.

```
critical  Anyone can download the .env file
          http://localhost:8899/.env
medium    1 text hard to read against the background
          http://localhost:8899
```

**A look inside your server** (optional), over your own SSH login: who can get in, open ports, the firewall and missing
updates. It only reads, and gives you the commands to fix what it finds.

```
high      ada can log in with a password
          SSH settings
medium    39 security updates not installed
          system updates
```

**Fixes that are tried first** (optional). Connect Claude and ask it to fix something. Paraxyte tries the fix on a copy of
your project, with your own tests, before anyone calls it a fix:

```
It works: the problem is gone, nothing new was found, and the project's tests pass.
```

**Your GitHub projects** (optional). Pick a repository from a list and check it without downloading it yourself.

## What it can check

| | Python | Other languages |
|---|---|---|
| Passwords and keys left in files | Yes | Yes |
| Packages with known holes | Yes | Yes, from a lock file such as `package-lock.json` |
| Security holes, bugs and slow code | Yes, and it knows Flask, Django and FastAPI best | Not yet |
| A running site | Yes | Yes, whatever it is built with |
| The server it runs on | Yes | Yes, on Linux |

Every check is a [plug-in](https://github.com/Haashiraaa/paraxyte/blob/main/docs/plug-ins.md), so a new language is one more scanner.
A report names the languages it could not check, and `paraxyte setup plugin go` starts a scanner of your own.

## Why Paraxyte

- **It never changes your project.** Checking only reads the code and never runs it.
- **It never attacks.** It asks for private files only on a site that you said is yours.
- **Your code stays with you.** The scanners run on your computer. See [what leaves it](https://github.com/Haashiraaa/paraxyte/blob/main/docs/private-data.md).
- **It says what it did not check.** A clean report is never sold as proof that a system is safe.

## Try it

You need Python 3.11.4 or newer, and [pipx](https://pipx.pypa.io):

```bash
pipx install paraxyte
paraxyte setup tools        # downloads three of the five scanners, after asking
paraxyte check ../shop      # the folder of your project
```

New to this? The [guide](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/README.md) goes step by step, for Windows, Linux and macOS.

## Documentation

| I want to... | Read |
|---|---|
| install it and do a first check | [The guide](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/README.md) |
| know what it looks for in my code | [Checking code](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/code.md) |
| check a running site | [Checking a site](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/site.md) |
| check how my server is locked down | [Checking a server](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/vps.md) |
| check a project on GitHub | [GitHub](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/github.md) |
| ask Claude about the results | [Claude](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/claude.md) |
| try a fix, with or without Docker | [Trying fixes](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/fixes.md) |
| change a setting | [Settings](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/settings.md) |
| solve a problem | [Troubleshooting](https://github.com/Haashiraaa/paraxyte/blob/main/docs/using/troubleshooting.md) |
| know what leaves my computer | [Private data](https://github.com/Haashiraaa/paraxyte/blob/main/docs/private-data.md) |
| add my own checks | [Plug-ins](https://github.com/Haashiraaa/paraxyte/blob/main/docs/plug-ins.md) |
| work on Paraxyte | [Development](https://github.com/Haashiraaa/paraxyte/blob/main/docs/development.md) |
| see what comes next | [Roadmap](https://github.com/Haashiraaa/paraxyte/blob/main/docs/roadmap.md) |

## License

[Apache-2.0](https://github.com/Haashiraaa/paraxyte/blob/main/LICENSE). Copyright 2026 Haashiraaa. The two fonts in `paraxyte/reporters/fonts` are under the SIL Open Font
License, and the accessibility checker axe-core in `paraxyte/browser` is under the MPL-2.0. Both licenses are next to them.
