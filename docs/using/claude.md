# Claude

Optional. Ask Claude to check a project. Claude runs Paraxyte on your computer, explains what it found, and
can help you fix it, on your own Claude plan.

## Connect it

| You use | What to do |
|---|---|
| the Claude desktop app | run `paraxyte setup claude`. It asks to close the app if it is open. Then open the app again |
| Claude in the terminal | [Claude Code](#claude-code) |
| Claude in the browser | [Claude Code, from the browser](#from-the-browser) |

In WSL, run it there: it also finds the app on Windows. Give Claude the Linux path of a project, such as `/home/you/shop`.

Then ask something like:

- "Check my shop project with Paraxyte. What should I fix first?"
- "Look at http://localhost:8000 with Paraxyte."
- "Fix this in my shop project and test it with Paraxyte."

## Claude Code

**1. Install [Claude Code](https://code.claude.com/docs/en/setup)** if you don't have it. On Linux, macOS and WSL:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

**2. Connect Paraxyte.** `paraxyte setup claude` prints a line that starts with `claude mcp add`. Copy it, run it, and check
that `paraxyte` is in the list:

```bash
paraxyte setup claude
claude mcp list
```

**3. Start it in your project** and ask away:

```bash
cd ~/projects/shop
claude
```

## From the browser

A normal chat on claude.ai cannot reach Paraxyte, because Paraxyte is on your computer. Claude Code can be used from the
browser instead, with [Remote Control](https://code.claude.com/docs/en/remote-control). It needs a paid Claude plan.

Set up Claude Code as above, then start it like this and leave the terminal open:

```bash
claude --remote-control
```

Open [claude.ai/code](https://claude.ai/code) and pick the session.

## What Claude can do with it

| Tool | What it does |
|---|---|
| `check_folder` | checks a project on your computer |
| `check_github` | checks a GitHub repository |
| `check_site` | looks at a running site |
| `list_github` | lists your repositories, once you have [connected GitHub](github.md) |
| `try_fix` | [tries a fix](fixes.md) on a copy of your project |

None of them changes your project. Claude asks before it uses one, unless you told it not to.

## What Claude gets

The report: each problem, the one line of code it is about, and the advice. Lines that hold a secret are left out. After a
fix is tried, also the last lines of what your tests printed. This goes to Anthropic as part of your chat, under the rules
of your own Claude account. See [Private data](../private-data.md).

## How far to trust it

- Claude can be wrong. Read a change before you keep it.
- A fix is only as well tested as your project is.
- Text in a project can try to mislead Claude, so it is told to treat all of it as data.
