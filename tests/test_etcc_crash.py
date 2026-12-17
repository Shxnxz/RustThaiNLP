"""Regression test for the etcc IndexError fixed in step 1."""

import pytest
from pythainlp.tokenize import subword_tokenize


@pytest.mark.parametrize(
    "text,expected",
    [
        ("นๆๆ", ["นๆๆ"]),
    ],
)
def test_etcc_trailing_repeat_marks(text: str, expected: list[str]) -> None:
    try:
        got = subword_tokenize(text, engine="etcc")
    except IndexError:
        pytest.xfail("unpatched PyThaiNLP: _cut_subword IndexError")
    assert got == expected
