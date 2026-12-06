"""A posting is text from outside: a long run in one line must not stall the reader.

Each shape below took time that grew with the square of its length. The limit is far above what the reader needs now, so a slow machine does not fail it.
"""

from __future__ import annotations

import time

import pytest

from jobomatic.fit.parser import parse_jd

_LENGTH = 40_000
_LIMIT_SECONDS = 5.0


@pytest.mark.parametrize(
    ("lead", "filler"),
    [
        ("", " "),
        ("C#", " "),
        ("C#", "."),
        ("C#", ":"),
        ("", "1"),
        ("1", " "),
        ("a (", " "),
        ("a (", "a"),
        ("C#", "\n"),
        ("C#", "\t"),
        ("SQL", " \t"),
        ("", "*"),
        ("Salary $", "("),
    ],
    ids=[
        "spaces",
        "after-a-skill",
        "dots",
        "colons",
        "digits",
        "figure",
        "bracket",
        "bracket-word",
        "line-breaks",
        "tabs",
        "mixed",
        "stars",
        "open-brackets",
    ],
)
def test_a_long_run_in_one_line_is_read_quickly(lead: str, filler: str) -> None:
    posting = f"Requirements\n- {lead}{filler * _LENGTH}x"
    started = time.perf_counter()
    parse_jd(posting)
    assert time.perf_counter() - started < _LIMIT_SECONDS
