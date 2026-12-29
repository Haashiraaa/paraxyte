# GitHub

Any public repository can be checked right away:

```bash
paraxyte check --github owner/name
```

It is downloaded to a temporary folder, which is deleted when the check is over. Only its default branch is checked.

## Connect your account

Optional. You need it for private repositories, and to pick one from a list.

```bash
paraxyte setup github
```

It asks which way you want:

| | Sign in with the browser | Paste a token |
|---|---|---|
| What you do | Type a short code on github.com, approve, and choose the repositories | Make a token on GitHub for the repositories you choose, with Contents set to read-only |
| What it can do | Only read | What you allowed, so give it no more than that |
| How long it lasts | As long as you use it once every six months | Until the date you chose |

Then pick a repository and a budget from the list:

```bash
paraxyte check --github
```

## Later

| I want to... | Run |
|---|---|
| change which repositories it may read (browser sign-in) | `paraxyte setup github --repositories` |
| connect again, or in the other way | `paraxyte setup github --rotate` |
| forget the connection | `paraxyte setup github --disconnect`, then remove it on GitHub too, at the address it shows |

The connection is saved in `~/.paraxyte/.env`, which only you can open, and is sent to nobody but GitHub.
