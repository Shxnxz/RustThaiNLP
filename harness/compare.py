"""Compare an implementation against the golden files.

    python -m harness.compare                       # all tasks, installed pythainlp
    python -m harness.compare longest --impl rustthainlp

Every record falls in one of four buckets:

* match: identical output (for spell ties: any tied candidate).
* mismatch: different output. Any mismatch fails.
* fixed: the reference raised an exception and this implementation
  returns a value. Listed so each one can be reviewed; does not fail.
* error: this implementation raises where the reference did not, or
  raises a different exception. Fails.

Exit status is 0 only at 100% agreement (no mismatch and no error).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from multiprocessing import Pool
from typing import Any

from harness import golden
from harness.tasks import TASKS, call

_fn: Any = None


@dataclass
class Result:
    task: str
    total: int = 0
    match: int = 0
    mismatch: list[dict[str, Any]] = field(default_factory=list)
    fixed: list[dict[str, Any]] = field(default_factory=list)
    error: list[dict[str, Any]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.mismatch and not self.error

    def summary(self) -> str:
        pct = 100.0 * self.match / self.total if self.total else 0.0
        return (
            f"{self.task}: {self.match}/{self.total} match ({pct:.3f}%), "
            f"{len(self.mismatch)} mismatch, {len(self.error)} error, "
            f"{len(self.fixed)} fixed"
        )


def _is_err(x: Any) -> bool:
    return isinstance(x, dict) and set(x) == {"error"}


def _init(task: str, impl: str) -> None:
    global _fn
    _fn = TASKS[task].get_impl(impl)


def _check(rec: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    got = call(_fn, rec["in"])
    want = rec["out"]
    # JSON turns tuples into lists; normalise the same way.
    got = json.loads(json.dumps(got, ensure_ascii=False))
    detail = {"i": rec["i"], "in": rec["in"], "want": want, "got": got}
    if got == want or ("tied" in rec and got in rec["tied"]):
        return "match", detail
    if _is_err(want) and not _is_err(got):
        return "fixed", detail
    if _is_err(got):
        return "error", detail
    return "mismatch", detail


def compare(task: str, impl: str = "pythainlp", jobs: int = 1) -> Result:
    _, records = golden.read(task)
    recs = list(records)
    res = Result(task, total=len(recs))
    if jobs > 1:
        with Pool(jobs, initializer=_init, initargs=(task, impl)) as pool:
            outcomes = pool.map(_check, recs, chunksize=32)
    else:
        _init(task, impl)
        outcomes = [_check(r) for r in recs]
    for kind, detail in outcomes:
        if kind == "match":
            res.match += 1
        else:
            getattr(res, kind).append(detail)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tasks", nargs="*", default=list(TASKS))
    ap.add_argument("--impl", default="pythainlp", choices=["pythainlp", "rustthainlp"])
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--show", type=int, default=5, help="examples to print per bucket")
    args = ap.parse_args()

    failed = False
    for name in args.tasks:
        res = compare(name, args.impl, args.jobs)
        print(res.summary())
        for bucket in ("mismatch", "error", "fixed"):
            for d in getattr(res, bucket)[: args.show]:
                print(f"  {bucket} #{d['i']}: in={d['in']!r:.80} want={d['want']!r:.120} got={d['got']!r:.120}")
        failed |= not res.ok
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
