# Checking a site

Paraxyte looks at a running site the way a visitor could. It never tries to break in, sends no forms and changes nothing.

```bash
paraxyte check --server shop.com
paraxyte check --server http://localhost:8000      # one on your own computer
```

| Check | Looks for | Needs |
|---|---|---|
| encryption | No encryption, a bad or ending certificate, TLS 1.0 and 1.1, pages that also work without `https://` | A live address |
| headers | Missing browser protections, cookies without `Secure` or `HttpOnly`, version numbers | Nothing |
| exposed | `.env`, `.git`, database files, backups and debug pages that [anyone can open](../../paraxyte/probes/exposed.toml) | Your word that the site is yours |
| secrets | [Passwords and keys](../../paraxyte/probes/secrets.toml) in the home page, its notes and the site's own scripts | Nothing |
| software | [Server programs](../../paraxyte/probes/software.toml) with known security holes, such as an old nginx, Apache or PHP | A server that shows its versions |
| design | Text that is hard to read, missing labels, broken pictures and more | [A browser](design.md) |

A check that can't run is named in the report, and the others go on.

## Old server software

Many servers tell every visitor which programs they run, such as `nginx/1.18.0`. Paraxyte looks those versions up in the
public list of known holes at [osv.dev](https://osv.dev), and says which version repairs them.

**It says "may have", because a version number is not proof.** Ubuntu, Debian and others often repair a hole without
changing the number. When the server says that it runs on one of these, the problem counts as medium. On the server itself,
installing the system's updates settles it.

A server that hides its versions can't be checked this way, and the report says so.

## Say that a site is yours

The `exposed` check asks for private files by name, so Paraxyte first asks you, once for each site:

```
? Is shop.com yours, or do you have permission to check it? (y/N)
```

After a no, the other checks still run. Your own computer needs no answer.

Claude can't answer for you. If you only use Paraxyte through [Claude](claude.md), say it once in a terminal:

```bash
paraxyte setup server shop.com
paraxyte setup server shop.com --forget      # take it back
```

Where nobody can answer, such as in CI, write the site on a line of its own in `~/.paraxyte/sites.txt`.

What is in an exposed file is never shown or saved. If it finds one, take the file off the site **and change every password
that was in it**: someone may have read it already.

## What it can't see

- Only the home page and up to 20 of its scripts are looked at, apart from the private files.
- A private file with a name that is not on the list.
- Holes that only show when someone tries them, such as SQL injection, scripts in a search box (XSS), or opening another
  person's order. [Checking the code](code.md) finds some of these.
- Holes in server programs that hide their version, and in ones that are not on the list, such as OpenSSH.
- Open ports, and settings and missing updates inside the server. [Checking a server from the inside](vps.md) does that.
- What the site does behind a login.
