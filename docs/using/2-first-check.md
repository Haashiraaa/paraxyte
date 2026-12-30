# Step 2: First check

At the end of this page you have a report about your project, and you know how to read it.

## Run it

```bash
paraxyte check ../shop
```

Name the folder of your project, or go there and run `paraxyte check`. Nothing in the project is changed, and its code
is not run.

## In the terminal

First the verdict, then every problem, the most serious first:

```
Not ready to go live. Fix 11 critical issues first.

critical  The key that protects logins is written in the code
          shop.py, line 15
critical  Text from a visitor is put straight into a database query
          shop.py, line 22
```

| Level | Means |
|---|---|
| critical | Fix this before anyone can reach the app |
| high | Serious. Fix it before you go live |
| medium | Fix it soon |
| low | Good to know |

When a check did not run, it is named right under the first line. A line at the end that starts with `Not checked:` says
why. The report is not complete then.

## In the browser

The full report opens by itself: the list on the left, your files in 3D in the middle, and the picked problem with its fix on
the right. Pick a problem in the list, or click a file or a glowing line. Drag the picture to turn it. The numbers at the
top show only one level.

Each level has its own color: critical is orange, high yellow, medium aqua and low violet. The file in the middle takes the
color of the problem you picked.

The page works offline and asks nothing of the internet. Only Paraxyte's own script can run in it, never code from your
project.

![The report](../images/report.png)

Reports are kept in `~/.paraxyte/reports`, outside your project, so they are never committed by accident.

## Say what you can spend

You see free fixes unless you say otherwise:

```bash
paraxyte check ../shop --budget some
```

`some` and `flexible` also show stronger fixes that cost money. For now both show the same ones. They only make a
difference in what Claude suggests, when you [ask it](claude.md).

## Good to know

- `--no-open` saves the report without opening the browser.
- The advice is ready-written and not tested on your code. To have a fix tried first, see [Trying fixes](fixes.md).
- A clean report is not proof that your app is safe. See [what it can't see](code.md#what-it-cant-see).
