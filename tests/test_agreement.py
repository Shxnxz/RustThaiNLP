"""100% agreement with the PyThaiNLP 5.4.1 golden files.

    python -m pytest tests                          # installed pythainlp
    RTN_IMPL=rustthainlp python -m pytest tests     # Rust ports

A mismatch or a new exception fails. A record where 5.4.1 raised and the
implementation now returns a value ("fixed") is allowed, but only for the
known crash listed in ALLOWED_FIXES, so no other change slips through.
"""

from __future__ import annotations

import os

import pytest

from harness.compare import compare
from harness.tasks import TASKS

IMPL = os.environ.get("RTN_IMPL", "pythainlp")
JOBS = int(os.environ.get("RTN_JOBS", max(1, (os.cpu_count() or 2) - 2)))

# etcc: _cut_subword IndexError, e.g. subword_tokenize("นๆๆ", engine="etcc").
ALLOWED_FIXES = {"etcc": "IndexError"}


@pytest.mark.parametrize("task", list(TASKS))
def test_agreement(task: str) -> None:
    try:
        res = compare(task, IMPL, JOBS)
    except NotImplementedError as e:
        pytest.skip(str(e))
    assert not res.mismatch, f"{res.summary()}; first: {res.mismatch[0]}"
    assert not res.error, f"{res.summary()}; first: {res.error[0]}"
    for d in res.fixed:
        assert d["want"] == {"error": ALLOWED_FIXES.get(task)}, d
