"""Read and write golden files: golden/<task>.jsonl.gz.

Line 1 is a header (task, versions, corpus commit, record count). Each
following line is one record:

    {"i": 12, "out": [...]}                 input is post 12 of the corpus
    {"i": 12, "in": [...], "out": [...]}    input stored (derived inputs)
    {"i": 3, "in": "word", "out": "...", "tied": [...]}   spell ties
"""

from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from harness.corpus import load_posts
from harness.tasks import TASKS

GOLDEN_DIR = Path(__file__).resolve().parent.parent / "golden"


def path_for(task: str) -> Path:
    return GOLDEN_DIR / f"{task}.jsonl.gz"


def write(task: str, header: dict[str, Any], records: list[dict[str, Any]]) -> Path:
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    path = path_for(task)
    # mtime=0 keeps the gzip bytes identical across re-recordings.
    with open(path, "wb") as raw, gzip.GzipFile(
        fileobj=raw, mode="wb", mtime=0, filename=""
    ) as gz:
        gz.write((json.dumps(header, ensure_ascii=False) + "\n").encode("utf-8"))
        for rec in records:
            gz.write((json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8"))
    return path


def read(task: str) -> tuple[dict[str, Any], Iterator[dict[str, Any]]]:
    """Return the header and an iterator of records with "in" filled in."""
    path = path_for(task)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} missing: run `python -m harness.record {task}` first"
        )
    f = gzip.open(path, "rt", encoding="utf-8")
    header = json.loads(f.readline())
    posts = load_posts() if TASKS[task].inputs_are_posts else None

    def records() -> Iterator[dict[str, Any]]:
        with f:
            for line in f:
                rec = json.loads(line)
                if posts is not None:
                    rec["in"] = posts[rec["i"]]
                yield rec

    return header, records()
