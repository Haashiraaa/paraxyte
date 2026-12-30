from __future__ import annotations

import pytest

from paraxyte.scanners.bandit import Bandit
from paraxyte.scanners.ruff import Ruff
from paraxyte.schemas import Category, Project, Severity

SLOW_LOOP = "def f(xs):\n    out = []\n    for x in xs:\n        if x:\n            out.append(x)\n    return out\n"


def write(practice: Project, name: str, text: str) -> None:
    path = practice.root / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)


def test_bandit_never_repeats_a_password(practice: Project):
    write(practice, "keys.py", 'password = "hunter2-secret"\n')
    found = [f for f in Bandit().scan(practice, 60) if f.file == "keys.py"]
    assert found[0].secret
    assert "hunter2" not in repr(found)


NO_SECRETS = """
PASSWORD = "SMTP_PASSWORD"
SECRET = "SHOP_GITHUB_SIGN_IN"
APP_TOKEN = "ghu_"
errors = {"expired_token": "the code is too old. Run it again."}
token_url = "/oauth/token"
token_uri = "https://example.com/oauth/token"
password = ""
rules = {"validate_token_resource": True}
answer = {"token_type": "bearer"}
"""
SECRETS = """
password = "hunter2"
db_password = "Summer_2026!"
token = "TRUE-9f8a7b6c5d"
admin_password = "MONKEY_HORSE"
smtp_pass = "http://me:pw@mail.example.com"
"""


def test_only_texts_that_can_be_a_secret_are_reported(practice: Project):
    write(practice, "names.py", NO_SECRETS)
    write(practice, "keys.py", SECRETS)
    found = [(f.file, f.line) for f in Bandit().scan(practice, 60) if f.file in ("names.py", "keys.py")]
    assert found == [("keys.py", line) for line in (2, 3, 4, 5, 6)]


PASSWORDS = """
password = "Sup3rS3cret!9"
token = "is not"
SECRET_KEY = "not needed"
def check(user, password_field="password2"):
    return login(user, password="hunter2x")
"""


@pytest.mark.parametrize(("file", "serious"), [("login.py", [2, 6]), ("test_login.py", []), ("test/login.py", [])])
def test_a_text_that_looks_like_a_real_password_is_serious(practice: Project, file: str, serious: list[int]):
    write(practice, file, PASSWORDS)
    found = [f for f in Bandit().scan(practice, 60) if f.file == file and f.secret]
    assert [f.line for f in found if f.severity is Severity.HIGH] == serious
    assert len(found) == 5


NO_CHECK = """
import httpx, requests
def send(token):
    requests.get("https://shop.test", headers={"Authorization": token}, timeout=5, verify=False)
    httpx.get("https://shop.test", headers={"Authorization": token}, verify=False)
    httpx.get("https://shop.test", headers={"Authorization": token})
"""


def test_a_request_that_trusts_any_certificate_is_serious(practice: Project):
    write(practice, "send.py", NO_CHECK)
    found = [f for f in Bandit().scan(practice, 60) if f.file == "send.py"]
    assert [(f.line, f.topic, f.severity) for f in found] == [(line, "no-tls-check", Severity.HIGH) for line in (4, 5)]


@pytest.mark.parametrize("scanner", [Bandit(), Ruff()])
def test_a_project_cannot_switch_checks_off(scanner: Bandit | Ruff, practice: Project):
    before = scanner.scan(practice, 60)
    write(practice, ".bandit", "[bandit]\nskips: B324,B301,B608\n")
    write(practice, "ruff.toml", 'exclude = ["*"]\n')
    assert before
    assert scanner.scan(practice, 60) == before


@pytest.mark.parametrize("scanner", [Bandit(), Ruff()])
def test_code_in_the_project_never_runs(scanner: Bandit | Ruff, practice: Project):
    planted = "open('it-ran', 'w').close()\n"
    for name in ("json.py", "ruff/__init__.py", "ruff/__main__.py", "bandit/__init__.py"):
        write(practice, name, planted)
    scanner.scan(practice, 60)
    assert not (practice.root / "it-ran").exists()


def test_installed_packages_are_left_out(practice: Project):
    write(practice, "venv/x.py", "")
    before = Bandit().scan(practice, 60)
    write(practice, "venv/x.py", "eval(input())\n")
    assert Bandit().scan(practice, 60) == before


def test_ruff_reports_slow_code_and_broken_files(practice: Project):
    write(practice, "slow.py", SLOW_LOOP)
    write(practice, "broken.py", "def (:\n")
    found = {f.file: f for f in Ruff().scan(practice, 60)}
    assert found["slow.py"].category is Category.SLOW
    assert found["broken.py"].topic == "syntax-error"


UNPACKS = """
import tarfile, zipfile
def unpack(file, folder):
    with zipfile.ZipFile(file) as archive:
        archive.extractall(folder)
    with tarfile.open(file) as archive:
        archive.extractall(folder)
"""


def test_only_a_tar_file_can_write_outside_its_folder(practice: Project):
    write(practice, "unpack.py", UNPACKS)
    assert [f.line for f in Bandit().scan(practice, 60) if f.file == "unpack.py"] == [7]
