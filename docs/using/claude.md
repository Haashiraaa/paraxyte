# Claude

Optional. Ask Claude to check a project in a normal chat. Claude runs Paraxyte on your computer, explains what it found, and
can help you fix it, on your own Claude plan.

## Connect it

```bash
paraxyte setup claude
```

It adds Paraxyte to the Claude desktop app, and prints the command for Claude Code. Start the app again afterwards.

Then ask something like:

- "Check my shop project with Paraxyte. What should I fix first?"
- "Look at http://localhost:8000 with Paraxyte."
- "Fix this in my shop project and test it with Paraxyte."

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
