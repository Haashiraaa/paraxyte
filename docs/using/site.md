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
| exposed | `.env`, `.git`, database files and debug pages that [anyone can open](../../paraxyte/probes/exposed.toml) | Proof that the site is yours |
| design | Text that is hard to read, missing labels, broken pictures and more | [A browser](design.md) |

A check that can't run is named in the report, and the others go on.

## Show that a site is yours

The `exposed` check asks for private files by name, so it only runs on your own site. Your own computer needs no proof.

```bash
paraxyte setup server shop.com
```

```
Do one of these on https://shop.com, whichever is easier:

  Put this in the <head> of your home page:
    <meta name="paraxyte" content="5c3e543f...">

  Or make https://shop.com/.well-known/paraxyte.txt show only this:
    5c3e543f...
```

The code is not a secret. It only works for this site, and only with Paraxyte on your computer.

What is in an exposed file is never shown or saved. If it finds one, take the file off the site **and change every password
that was in it**: someone may have read it already.

## What it can't see

- Only the home page is looked at, apart from the private files.
- No list of known holes in server programs is used yet.
- What the site does behind a login.
