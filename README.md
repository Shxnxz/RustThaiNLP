# RustThaiNLP

Make the slowest parts of [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp)
faster, with output identical to PyThaiNLP, so users can switch without any
change in results. Where an algorithm fix in Python is enough, it goes
upstream as a plain Python PR; where it is not, the hot loop is ported to
Rust (PyO3) in this repo, aiming to upstream into PyThaiNLP or
[nlpO3](https://github.com/PyThaiNLP/nlpo3).

## Rules

- **Correctness first.** Every change must match PyThaiNLP 5.4.1 on the
  wisesight-sentiment corpus before any speed claim (`tests/`).
- **Benchmark everything.** Same corpus, same machine, before and after
  (`harness/bench.py`, results in `bench_results/`).
- **Port only what profiling shows is CPU-bound;** prefer an algorithm fix.

## Layout

| path | what |
|---|---|
| `crates/rustthainlp/` | the one Rust crate (PyO3, built with maturin) |
| `python/rustthainlp/` | Python package around the compiled `_rustthainlp` module |
| `harness/` | corpus loader, golden recorder, comparison, benchmark |
| `golden/` | golden outputs from PyThaiNLP 5.4.1, gzipped JSON lines |
| `tests/` | 100% agreement test against the golden files |
| `bench_results/` | benchmark results, one JSON file per run |
| `patches/pythainlp/` | upstream PyThaiNLP changes, as `git format-patch` files |
| `docs/` | notes and PR drafts |

## Corpus

[wisesight-sentiment](https://github.com/PyThaiNLP/wisesight-sentiment)
(CC0), pinned to commit `c1d0636`, all four files (`neg`, `neu`, `pos`,
`q`): 26,737 posts, 2.4 M characters. `harness/corpus.py` downloads it to
`data/` and checks SHA-256.

## Functions under test

| task | call | inputs |
|---|---|---|
| `longest` | `tokenize.longest.segment(post)` | every post |
| `etcc` | `subword_tokenize(post, engine="etcc")` | every post |
| `pos_tag` | `pos_tag(tokens, engine="perceptron", corpus="orchid")` | newmm tokens of every post |
| `han_solo` | `subword_tokenize(post, engine="han_solo")` | every post |
| `crfcut` | `sent_tokenize(post, engine="crfcut")` | every post |
| `spell` | `spell.correct(word, engine="pn")` | first 5,000 unique Thai newmm tokens |

Exceptions are recorded as data (`{"error": "IndexError"}`): 5.4.1 raises
on 44 posts in `etcc`. For `spell`, the winner among candidates of equal
frequency depends on set order and `PYTHONHASHSEED`; such words are stored
with all tied candidates and any of them is accepted. In this sample there
are none, and results were the same under three hash seeds.

## Use

Python 3.12 on Windows (PowerShell); paths are the same elsewhere.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install "pythainlp==5.4.1" python-crfsuite pytest
```

```powershell
.venv\Scripts\python -m harness.record
```

```powershell
.venv\Scripts\python -m harness.compare
```

```powershell
.venv\Scripts\python -m pytest
```

```powershell
.venv\Scripts\python -m harness.bench longest --label before
```

`harness.record` refuses to run unless PyThaiNLP 5.4.1 is installed. To
test a patched PyThaiNLP, install it editable in a second venv
(`.venv-fix`) and run `compare`, `pytest` and `bench` there. For the Rust
ports, build with `maturin develop --release` and pass
`--impl rustthainlp` (or set `RTN_IMPL=rustthainlp` for pytest).

## Status

- Step 0 (this harness): done. The Rust crate is a skeleton until Rust is
  installed on the build machine.
- Step 1 (pure-Python fix of `longest` and of an `etcc` crash): done
  locally, 32x faster with identical output. See
  [docs/step1-upstream-prs.md](docs/step1-upstream-prs.md). Not yet sent
  upstream.
