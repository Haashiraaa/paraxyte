"""Connects to GitHub, so your private repositories can be checked.

    paraxyte setup github                   in the browser, or with a token
    paraxyte setup github --rotate          connects again, or in the other way
    paraxyte setup github --repositories    changes which ones Paraxyte may read
    paraxyte setup github --disconnect      forgets the connection
"""
from __future__ import annotations

import argparse
import webbrowser

from paraxyte.accounts import github as account
from paraxyte.config.env_file import remove_secret, save_secret
from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SettingsError
from paraxyte.schemas import Option
from paraxyte.scripts._ask import ask_hidden, choose, need_person
from paraxyte.sources.github import Github

TOKEN = "PARAXYTE_GITHUB_TOKEN"
TOKENS_PAGE = "https://github.com/settings/personal-access-tokens"
NEW_TOKEN_PAGE = f"{TOKENS_PAGE}/new?name=Paraxyte&contents=read"
APPS_PAGE = "https://github.com/settings/installations"
WAYS = [
    Option("browser", "Sign in with the browser", "\n     Quickest. You approve it on github.com."),
    Option("token", "Paste a token", "\n     You make it yourself, for the repositories you choose."),
    Option("", "Not now", "\n     Public repositories still work."),
]
SHOWN = 5


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup github", description="Connects to GitHub.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rotate", action="store_true", help="connect again, or in the other way")
    group.add_argument("--repositories", action="store_true", help="change which ones Paraxyte may read")
    group.add_argument("--disconnect", action="store_true", help="forget the connection")
    args = parser.parse_args(argv)
    if args.disconnect:
        return disconnect()
    need_person("connecting to GitHub needs a terminal where you can answer.")
    if args.repositories:
        return change_repositories()
    if is_connected() and not args.rotate:
        print("You are already connected. To connect again or in the other way, add --rotate.")
        return 0
    way = choose("How do you want to connect to GitHub?", WAYS)
    return {"browser": with_browser, "token": with_token}.get(way, lambda: 0)()


def is_connected() -> bool:
    settings = get_settings()
    return bool(settings.github_token or settings.github_sign_in)


def with_browser() -> int:
    code = account.ask_code()
    print(f"\nYour code is  {code.shown}")
    open_page(account.CODE_PAGE)
    print("Waiting for you to approve it in the browser...")
    sign_in = account.wait_for_approval(code)
    github = Github({"token": sign_in.access})
    account.save(sign_in)
    remove_secret(TOKEN)                # only now, so a failed sign-in leaves the old way working
    if not github.choices():
        print("\nApproved. Now choose which repositories Paraxyte may read.")
        choose_repositories()
    show(github)
    print("\n  See more or fewer   paraxyte setup github --repositories")
    print("  Disconnect          paraxyte setup github --disconnect")
    return 0


def with_token() -> int:
    print("\n1. Under Repository access, pick the repositories, for example only one.")
    print("2. Under Permissions, set Contents to Read-only. Nothing else is needed.")
    open_page(NEW_TOKEN_PAGE)
    token = ask_hidden("Paste the token (it stays hidden):")
    if not token:
        raise SettingsError("no token was given, so nothing was saved.")
    show(Github({"token": token}))      # fails when GitHub does not accept it
    save_secret(TOKEN, token)
    account.forget()
    print("\n  Use another token   paraxyte setup github --rotate")
    return 0


def change_repositories() -> int:
    if get_settings().github_token or not get_settings().github_sign_in:
        raise SettingsError(f"this is for the browser sign-in. A token is changed on {TOKENS_PAGE}")
    choose_repositories()
    show(Github({"token": account.current_token()}))
    return 0


def choose_repositories() -> None:
    open_page(account.REPOSITORIES_PAGE)
    input("Press Enter when you have saved your choice there. ")


def show(github: Github) -> None:
    """Says who is connected, and what can be read."""
    who, names = github.account(), [choice.target for choice in github.choices()]
    more = f" and {len(names) - SHOWN} more" if len(names) > SHOWN else ""
    print(f"\nConnected as {who.login}")
    print(f"  Repositories in your list: {len(names)}" + (f" ({', '.join(names[:SHOWN])}{more})" if names else ""))
    if who.expires:
        print(f"  The token stops working on {who.expires:%d %B %Y}")


def disconnect() -> int:
    remove_secret(TOKEN)
    account.forget()
    if is_connected():
        raise SettingsError(f"{TOKEN} is set outside Paraxyte, in your terminal's settings. Remove it there.")
    print("Paraxyte has forgotten the connection. To end it on GitHub too, remove Paraxyte or the token there:")
    print(f"  {APPS_PAGE}\n  {TOKENS_PAGE}")
    return 0


def open_page(url: str) -> None:
    """The address is always shown: not every terminal can open a browser."""
    input(f"Press Enter to open {url} ")
    if not webbrowser.open(url):
        print("The browser did not open. Copy the address into it yourself.")
