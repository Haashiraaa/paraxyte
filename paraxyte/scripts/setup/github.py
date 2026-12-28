"""Signs in to GitHub, so your private repositories can be checked.

    paraxyte setup github
    paraxyte setup github --rotate      replaces the token saved before
"""
from __future__ import annotations

import argparse
from getpass import getpass

from paraxyte.config.env_file import save_secret
from paraxyte.config.settings import get_settings
from paraxyte.exceptions.errors import SettingsError
from paraxyte.sources.github import Github

HOW = """Paraxyte needs a token that can only read:
  1. Open https://github.com/settings/personal-access-tokens/new
  2. Choose the repositories it may see.
  3. Under Permissions, give Contents "Read-only". Nothing else is needed.
"""


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="paraxyte setup github", description="Signs in to GitHub.")
    parser.add_argument("--rotate", action="store_true", help="replace the token saved before")
    rotate = parser.parse_args(argv).rotate
    if get_settings().github_token and not rotate:
        print("You are already signed in. To use another token, add --rotate.")
        return 0
    print(HOW)
    token = getpass("Paste the token (it stays hidden): ").strip()
    if not token:
        raise SettingsError("no token was given, so nothing was saved.")
    count = len(Github({"token": token}).choices())      # fails when GitHub does not accept it
    path = save_secret("PARAXYTE_GITHUB_TOKEN", token)
    print(f"Signed in. {count} repositories can be checked. The token is saved in {path}")
    return 0
