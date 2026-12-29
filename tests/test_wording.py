from __future__ import annotations

import pytest

from paraxyte.wording import plural


@pytest.mark.parametrize(("count", "noun", "expected"), [
    (1, "check", "1 check"), (2, "check", "2 checks"),
    (1, "button or link", "1 button or link"), (4, "button or link", "4 buttons or links"),
])
def test_plural(count: int, noun: str, expected: str):
    assert plural(count, noun) == expected
