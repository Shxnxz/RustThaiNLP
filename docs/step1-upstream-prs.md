# Step 1: two PyThaiNLP pull requests (drafts, not sent)

Both are prepared on branches of a local clone of
`PyThaiNLP/pythainlp` at `main` = `3e686883`, kept in `vendor/pythainlp`
(gitignored). The commits are also saved as patches in
`patches/pythainlp/`, so they can be applied to a fresh clone with
`git am patches/pythainlp/000*.patch`.

PyThaiNLP's `AGENTS.md` asks for a bug fix in its own pull request, apart
from a behaviour-preserving change, so this is two PRs, not one.

Nothing has been pushed to GitHub or opened upstream.

## Verification (both PRs)

- Golden files from PyThaiNLP 5.4.1 on all 26,737 wisesight-sentiment
  posts: `longest`, `etcc`, `pos_tag`, `han_solo`, `crfcut`, `spell`
  all match 100%. The only difference is `etcc` on 44 posts where 5.4.1
  raised `IndexError` and now returns tokens.
- Differential fuzz of `longest` against the 5.4.1 code: 40,000 random
  dictionaries and texts (Thai, Latin, digits, Thai digits, tabs, CR/LF,
  NBSP, ideographic space, empty and whitespace-only dictionary words):
  0 differences.
- `python -m unittest tests.core`: 680 tests, same result as `main`
  (one Windows-only error in `test_security` symlink test, on `main` too).
- `ruff check` and `ruff format --check` clean on changed files.

## Benchmark (same machine, same corpus, single process)

AMD Ryzen AI 9 465, Windows 11, Python 3.12.5. Milliseconds per post,
26,737 posts. `bench_results/*.json` has the raw numbers.

| function | version | total | mean | median | p90 | p99 | max |
|---|---|---|---|---|---|---|---|
| longest | 5.4.1 | 49.5 s | 1.851 | 0.130 | 2.930 | 33.50 | 320.0 |
| longest | patched | 1.57 s | 0.059 | 0.026 | 0.140 | 0.481 | 1.5 |
| etcc | 5.4.1 | 88.6 s | 3.312 | 0.217 | 5.285 | 59.19 | 615.3 |
| etcc | patched | 2.68 s | 0.100 | 0.046 | 0.240 | 0.794 | 2.6 |

Total time: 32x faster for `longest`, 33x for `etcc`. The tail gains most
(p99 70x, max 210x), because the old cost grew with the cube of post length.

---

## PR 1: `perf/longest-trie-prefixes`

```text
Speed up longest tokenizer with Trie.prefixes()
```

```markdown
- `tokenize.longest` finds dictionary words with one trie walk per position
- About 30x faster on wisesight-sentiment (p99 70x); output unchanged
- New tests pin the lookahead, including an empty dictionary word
```

```markdown
`LongestMatchTokenizer` sliced the rest of the text at every position and
looked up each prefix in the trie (`text[0:pos] in trie` for every `pos`),
and did the same again for the next-word check. That is cubic in the text
length. It now calls `Trie.prefixes(text, pos)` to get the words that
start at a position in one walk, and skips whitespace by index instead of
copying and stripping the rest of the text.

Output is identical to 5.4.1: all 26,737 wisesight-sentiment posts, and a
differential fuzz of 40,000 random dictionaries and texts. An empty word in
the dictionary still makes every lookahead valid, as before.

wisesight-sentiment, ms per post: median 0.130 -> 0.026, p99 33.5 -> 0.48,
max 320 -> 1.5; total 49.5 s -> 1.6 s. `etcc` uses this tokenizer and gets
the same gain (88.6 s -> 2.7 s).
```

Changelog (`### Changed`, in the commit):

```markdown
- `tokenize.longest`: find dictionary words with one trie walk per position
  (`Trie.prefixes()`), about 30 times faster on long texts; same output
```

The changelog entry still needs its `([#NNNN])` link once the PR number
exists.

## PR 2: `fix/etcc-cut-subword-index`

```text
Fix IndexError in etcc on text ending with ๆ
```

```markdown
- `subword_tokenize(engine="etcc")` raised `IndexError` on some text that
  ends with "ๆ", such as "Noๆ" or "นๆๆ" (44 of 26,737 wisesight posts)
- Loop now stops on `i >= len`; all other output unchanged
```

```markdown
`etcc._cut_subword` merges a lone ending character into the token before
it. When that token is the last one, the list shrinks and the index steps
past its end; the loop only stopped on `i == len_tokens`, so it read
`tokens[len]` and raised `IndexError`. It now loops while `i < len_tokens`.

On wisesight-sentiment, 44 posts raised before and now return tokens
(for example "จริงๆๆ" -> ["จ", "ริงๆๆ"]). Every other post gives the same
output as 5.4.1. Regression tests added.

Not changed here: after a merge the loop also skips the next token, so in
`["ก", "า", "ๆ"]` the "ๆ" is not merged. That changes output, so it would
need its own issue and PR.
```

Changelog (`### Fixed`, in the commit):

```markdown
- `subword_tokenize()`: with `etcc`, some text that ends with "ๆ", such as
  "Noๆ" or "นๆๆ", no longer raises `IndexError`
```
