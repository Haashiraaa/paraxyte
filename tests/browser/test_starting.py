"""What is said when the browser does not start. The first error is one that Playwright really gave."""
from __future__ import annotations

from paraxyte.browser.visit import why_not

FAILED = "BrowserType.launch: Target page, context or browser has been closed"
LIBRARY = (
    f"{FAILED}\nBrowser logs:\n\n<launched> pid=11948\n[pid=11948][err] /home/a/chrome-headless-shell: "
    "error while loading shared libraries: libnspr4.so: cannot open shared object file: No such file or directory"
)


def test_a_missing_library_is_named():
    assert "It needs libnspr4.so," in why_not(LIBRARY)


def test_other_reasons_are_passed_on():
    assert FAILED in why_not(f"{FAILED}\nmore")
    assert "paraxyte setup browser" in why_not(FAILED)
