"""Benchmark one task on the golden inputs (same corpus every run).

    python -m harness.bench longest
    python -m harness.bench longest --impl rustthainlp --label rust-v0
    python -m harness.bench spell --limit 500

Single process, one call per input, timed with perf_counter_ns. A few
untimed warm-up calls first load dictionaries and models. Reports total
time, mean ms per input, and the median and tail (p90, p99, max), and
writes the full result as JSON under bench_results/.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from harness import golden
from harness.tasks import TASKS, call

RESULTS_DIR = Path(__file__).resolve().parent.parent / "bench_results"


def _pct(sorted_ms: list[float], q: float) -> float:
    if not sorted_ms:
        return 0.0
    k = min(len(sorted_ms) - 1, max(0, round(q * (len(sorted_ms) - 1))))
    return sorted_ms[k]


def bench(task: str, impl: str, limit: int | None, warmup: int) -> dict:
    import pythainlp

    _, records = golden.read(task)
    inputs = [r["in"] for r in records]
    if limit:
        inputs = inputs[:limit]
    fn = TASKS[task].get_impl(impl)
    for arg in inputs[:warmup]:
        call(fn, arg)

    times_ns: list[int] = []
    t_all = time.perf_counter_ns()
    for arg in inputs:
        t0 = time.perf_counter_ns()
        call(fn, arg)
        times_ns.append(time.perf_counter_ns() - t0)
    wall_s = (time.perf_counter_ns() - t_all) / 1e9

    ms = sorted(t / 1e6 for t in times_ns)
    slowest = sorted(range(len(times_ns)), key=times_ns.__getitem__, reverse=True)[:5]
    return {
        "task": task,
        "impl": impl,
        "pythainlp": pythainlp.__version__,
        "pythainlp_path": str(Path(pythainlp.__file__).parent),
        "python": platform.python_version(),
        "machine": platform.processor() or platform.machine(),
        "platform": platform.platform(),
        "n": len(inputs),
        "total_s": wall_s,
        "mean_ms": statistics.fmean(ms) if ms else 0.0,
        "median_ms": _pct(ms, 0.5),
        "p90_ms": _pct(ms, 0.9),
        "p99_ms": _pct(ms, 0.99),
        "max_ms": ms[-1] if ms else 0.0,
        "slowest": [
            {"index": i, "ms": times_ns[i] / 1e6, "chars": len(str(inputs[i]))}
            for i in slowest
        ],
        "when": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("task", choices=list(TASKS))
    ap.add_argument("--impl", default="pythainlp", choices=["pythainlp", "rustthainlp"])
    ap.add_argument("--limit", type=int, default=None, help="first N inputs only")
    ap.add_argument("--warmup", type=int, default=20)
    ap.add_argument("--label", default=None, help="name for the result file")
    args = ap.parse_args()

    r = bench(args.task, args.impl, args.limit, args.warmup)
    print(
        f"{r['task']} [{r['impl']} {r['pythainlp']}] n={r['n']} total={r['total_s']:.2f}s "
        f"mean={r['mean_ms']:.3f} median={r['median_ms']:.3f} p90={r['p90_ms']:.3f} "
        f"p99={r['p99_ms']:.3f} max={r['max_ms']:.1f} ms/input"
    )
    RESULTS_DIR.mkdir(exist_ok=True)
    label = args.label or f"{r['impl']}-{r['pythainlp']}"
    out = RESULTS_DIR / f"{r['task']}-{label}.json"
    out.write_text(json.dumps(r, indent=2), encoding="utf-8")
    print(f"-> {out.relative_to(RESULTS_DIR.parent)}")


if __name__ == "__main__":
    main()
