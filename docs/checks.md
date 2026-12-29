# What Paraxyte checks

There are two kinds of checks. `paraxyte check` reads a project's code. `paraxyte check --server shop.com` looks at a
running site the way a visitor could. Neither one attacks, and a clean report is not proof that a system is safe.

## Your code

| Scanner | Looks for |
|---|---|
| Opengrep, with [our own rules](../paraxyte/rules) | Injection, unsafe settings and slow queries in Flask, Django and FastAPI |
| Bandit | Security holes in Python |
| Ruff | Bugs and slow code |
| OSV-Scanner | Packages with known security holes |
| Gitleaks | Passwords and keys left in files |

## A running site

| Check | Looks for | Needs |
|---|---|---|
| encryption | No encryption, a bad or ending certificate, old TLS versions | A live address |
| headers | Missing browser protections, weak cookies, version numbers | Nothing |
| exposed | Private files and debug pages that anyone can open | Proof that the site is yours |
| design | See below | A browser |

## Design and accessibility

The home page is opened in a real browser with no window, at the size of a phone (390 by 844) and of a computer (1280 by
800). Nothing is clicked or filled in. The page loads as it does for any visitor, so your visitor counter may count two
visits, and other sites it loads things from will be asked for them.

**Can people read and use it?** This part is done by [axe-core](https://github.com/dequelabs/axe-core), with its rules
for WCAG 2.0, 2.1 and 2.2, levels A and AA. They include:

- text too close in color to its background
- pictures without a description, and fields, buttons and links without a name
- no page title or language, and zooming switched off
- buttons and links too small to tap

**Does it work?** Pictures that do not load, script errors, a page wider than the screen, and pages never made for phones.

**Does it look like one whole?**

| Reported when one page has | Limit |
|---|---|
| Text smaller than | 12 pixels |
| Different fonts | more than 3 |
| Different text sizes | more than 8 |
| Pairs of colors that look the same but are not | 3 or more |

These last limits are our own rule of thumb, so they are always reported as low.

Design problems are never more than medium. They keep people out, but they are not holes in the security.

### What it cannot see

- Only the home page. Pages behind a login are not opened.
- Tools find only part of all accessibility problems. Try the page with a keyboard and a screen reader too.
- It does not judge taste, only things that can be measured.

### Using your own browser

Paraxyte uses the browser from `paraxyte setup browser`, or else Chrome, Edge or Chromium when it finds one. To name one
yourself, list every check you want in `~/.paraxyte/config.toml`:

```toml
probes = [
  { name = "encryption" }, { name = "headers" }, { name = "exposed" },
  { name = "design", settings = { program = "/usr/bin/chromium" } },
]
```

axe-core comes with Paraxyte (`paraxyte/browser/axe.min.js`, version 4.14.1, unchanged) under its own license, the
[MPL-2.0](../paraxyte/browser/axe-LICENSE.txt).
