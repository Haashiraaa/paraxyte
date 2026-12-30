# Roadmap

Each stage gives something that works, and has one test to pass before the next begins.

| Stage | State | Move on when |
|---|---|---|
| 1. Version one spec | Done | The spec and the mockups are approved |
| 2. Code checker | Done | It finds the planted problems in three practice apps |
| 3. Tested, budget-aware fixes | Built | Fixes solve the issue and the app still works |
| 4. Server and design checks, then release | Built | A few developers use it on their own projects |

## What is built

**Stage 2:** five scanners behind one command, one report in the terminal and the browser, picking a project from GitHub, a
browser sign-in for private repositories, and a connector for Claude.

**Stage 3:** `try_fix`, which Claude uses to try a fix on a copy. It scans before and after, and runs the project's own
tests, in Docker or [without it](using/fixes.md). Which fixes are suggested follows the budget you choose.

**Stage 4:** `paraxyte check --server` for encryption, headers, exposed files, design and accessibility,
`paraxyte check --vps` for [how a server is locked down](using/vps.md), and the
[guide](using/README.md).

## Not tried enough yet

- `try_fix` on many real projects. So far it was tried on five, two of them real
- the connector in the Claude desktop app on Windows
- anything on macOS
- `check --server` on many real sites
- `check --vps` on real servers. So far it was tried on a test server and one real one

If you use one of these, [tell us how it went](https://github.com/Haashiraaa/paraxyte/issues).

## Ideas, not started

- Explanations written by an AI model with your own key, with a limit on what it may cost. Claude can already explain a
  report through the connector.
- Design checks of more pages than the home page
- Scanners for the code of other languages than Python. Anyone can [add one](plug-ins.md)
