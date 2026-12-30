# Private data

The scanners run on your computer. Your code is not sent to the makers of Paraxyte, and neither is anything else.

## What leaves your computer

| When | What goes | To |
|---|---|---|
| every check of code | names and versions of your project's packages | osv.dev and deps.dev, both run by Google |
| a project has a language that Paraxyte can't check | a question for the newest version of Paraxyte, and nothing about the project | PyPI |
| `paraxyte setup tools` | nothing but the download itself | GitHub |
| `paraxyte setup browser` | nothing but the download itself | Playwright's download servers, run by Microsoft |
| you check a GitHub repository | your GitHub connection, if you made one | GitHub |
| you check a site that shows the versions of its programs | those names and versions, and not the address | osv.dev, run by Google |
| you check a site | ordinary visits | that site, and what its page loads |
| you check a [server from the inside](using/vps.md) | your own SSH login, and your `sudo` password if you give it | that server |
| you use [Claude](using/claude.md) | the report, and the last lines of your tests | Anthropic |
| you [try a fix](using/fixes.md) | names of the packages to install, and with Docker the download of a Python image | PyPI and Docker Hub |

To stop the first one, name the other scanners in your [settings](using/settings.md) and leave out `osv`.

## What is taken out

- A line of code that holds a secret is not shown, in the report or to Claude.
- What is in an exposed file on a site is never shown or saved. The same goes for a password or key in a page's code.
- On a server, what is in `.env` files, keys and passwords is not read. Your `sudo` password is never saved.
- `.env` files are left out of the copies that fixes are tried on.

**It can't catch everything.** A report shows lines of your code. Read it before you share it.

## What is saved

Everything is in `~/.paraxyte` on your own computer: reports, settings, and your GitHub connection in `.env`, which only you
can open. See [where everything is](using/settings.md#where-everything-is).
