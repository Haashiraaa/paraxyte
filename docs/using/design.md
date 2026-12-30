# Design and accessibility

Optional. The home page is opened in a real browser with no window, at the size of a phone (390 by 844) and of a computer
(1280 by 800), to see if people can read and use it.

## Turn it on

```bash
pipx install --force "paraxyte[design]"
paraxyte setup browser      # not needed if you have Chrome, Edge or Chromium
```

This takes about 130 MB, and the browser about 100 MB to download. Chrome on Windows does not count for WSL.

From then on it is part of every [site check](site.md):

```bash
paraxyte check --server shop.com
```

Nothing is clicked or filled in. The page loads as it does for any visitor, so your visitor counter may count two visits, and
other sites it loads things from will be asked for them.

## What it looks for

**Can people read and use it?** This part is done by [axe-core](https://github.com/dequelabs/axe-core), with its rules for
WCAG 2.0, 2.1 and 2.2, levels A and AA. They include:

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

## What it can't see

- Pages other than the home page, and pages behind a login.
- Most of what makes a page hard to use. Try it with a keyboard and a screen reader too.
- Taste. It only reports what can be measured.

## Use your own browser

Paraxyte uses the browser from `paraxyte setup browser`, or else Chrome, Edge or Chromium when it finds one. To name one
yourself, list every check you want in [config.toml](settings.md):

```toml
probes = [
  { name = "encryption" }, { name = "headers" }, { name = "exposed" }, { name = "secrets" },
  { name = "software" },
  { name = "design", settings = { program = "/usr/bin/chromium" } },
]
```

axe-core comes with Paraxyte, unchanged (version 4.14.1), under the [MPL-2.0](../../paraxyte/browser/axe-LICENSE.txt).
