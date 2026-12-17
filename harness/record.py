"""Record golden outputs from the installed PyThaiNLP.

Run this only in the reference environment (.venv, PyThaiNLP 5.4.1).

    python -m harness.record                 # all tasks
    python -m harness.record longest etcc    # some tasks
    python -m harness.record --jobs 8        # worker processes

Workers only split the work; every output is still produced by the same
PyThaiNLP code, and records are written back in input order.
"""

from __future__ import annotations

import argparse
import os
import platform
import sys
import time
from multiprocessing import Pool
from typing import Any

from harness import golden
from harness.corpus import COMMIT, load_posts
from harness.tasks import TASKS, call

_worker_task: str | None = None
_worker_fn: Any = None


def _init(task_name: str) -> None:
    global _worker_task, _worker_fn
    _worker_task = task_name
    _worker_fn = TASKS[task_name].get_impl("pythainlp")


def _run_one(item: tuple[int, Any]) -> dict[str, Any]:
    i, arg = item
    task = TASKS[_worker_task]  # type: ignore[index]
    out = call(_worker_fn, arg)
    rec: dict[str, Any] = {"i": i}
    if not task.inputs_are_posts:
        rec["in"] = arg
    rec["out"] = out
    if task.annotate is not None and not (isinstance(out, dict) and "error" in out):
        rec.update(task.annotate(arg, out))
    return rec


def record(task_name: str, posts: list[str], jobs: int) -> None:
    import pythainlp

    task = TASKS[task_name]
    t0 = time.perf_counter()
    inputs = task.make_inputs(posts)
    items = list(enumerate(inputs))
    if jobs > 1:
        with Pool(jobs, initializer=_init, initargs=(task_name,)) as pool:
            records = pool.map(_run_one, items, chunksize=32)
    else:
        _init(task_name)
        records = [_run_one(it) for it in items]

    errors = sum(1 for r in records if isinstance(r["out"], dict) and "error" in r["out"])
    ties = sum(1 for r in records if "tied" in r)
    header = {
        "task": task_name,
        "description": task.description,
        "pythainlp": pythainlp.__version__,
        "python": platform.python_version(),
        "corpus": f"wisesight-sentiment@{COMMIT}",
        "count": len(records),
        "errors": errors,
        "ties": ties,
    }
    path = golden.write(task_name, header, records)
    print(
        f"{task_name}: {len(records)} records, {errors} errors, {ties} ties, "
        f"{time.perf_counter() - t0:.1f}s -> {path.name}"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tasks", nargs="*", default=list(TASKS))
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    args = ap.parse_args()

    import pythainlp

    if pythainlp.__version__ != "5.4.1":
        sys.exit(
            f"golden files must come from PyThaiNLP 5.4.1, found {pythainlp.__version__}"
        )
    posts = load_posts()
    for name in args.tasks:
        record(name, posts, args.jobs)


if __name__ == "__main__":
    main()
