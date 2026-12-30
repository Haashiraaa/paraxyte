# Checking a server from the inside

You rent a server, such as a VPS, and want to know if it is locked down well. Paraxyte logs in over SSH, reads its settings
and says what to change. It changes nothing itself and installs nothing there.

```bash
paraxyte check --vps me@shop.com
```

Give it what you give to `ssh`: a login, a name from your `~/.ssh/config`, or `ssh://me@shop.com:2222` for another port.
If `ssh me@shop.com` works, this works too.

| Check | Looks for |
|---|---|
| ssh | Logins with a password, root logins, and nothing that stops guessing |
| accounts | A second root account, sudo without a password. It also lists the administrators, so you can check them |
| firewall | No firewall, or one that forgets IPv6 |
| ports | [Databases and other programs](../../paraxyte/inspectors/ports.toml) that can be reached from outside, and apps that run as root |
| updates | Missing security updates, automatic updates that are off, a restart that is needed, a system that is too old |
| files | `.env` files that every account on the server can read |
| postgres | PostgreSQL logins without a password, and accounts with too much power |

## Your sudo password

Some settings can only be read with `sudo`. Paraxyte asks for your password, uses it for this one check and does not save
it. Press Enter to go on without: the report then names what it couldn't check. As `root`, or when `sudo` asks no password,
there is no question.

## Before you change SSH or the firewall

A mistake there can lock you out. **Keep the terminal that you are logged in with open**, and try a new login in a second
one before you close it. Most providers also have a console on their website for when it does go wrong.

## How it works

- [One script](../../paraxyte/servers/look.sh) with everything it asks the server. It only reads, and you can read it too.
- For the open ports, it asks the server which ones are in use, and then tries to connect to them from your computer. It
  sends nothing. This also sees a firewall at your provider, and ports that Docker opens around `ufw`.
- What is in `.env` files, keys and passwords is never read.
- The server's own logs show the login and the use of `sudo`, as always.

## What it can't see

- It is for Linux. Missing updates are only found on systems with `apt`, such as Ubuntu and Debian.
- Inside Docker containers, also a database that runs in one.
- Ports over a private network: when your computer reaches the server that way, they are named but not tried. UDP is not
  looked at.
- A firewall at your provider, apart from what the open ports show.
- If someone has already broken in. A server that was taken over can also lie about itself.
- Claude can't start this check. It runs in your terminal only.

To look at your site the way a visitor does, see [Checking a site](site.md).
