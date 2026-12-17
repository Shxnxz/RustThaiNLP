"""The functions under test, and how their inputs come from the corpus.

Each task turns the corpus into a list of inputs, and calls one PyThaiNLP
function on each input. The golden file stores the inputs next to the
outputs, so a later comparison never depends on another tokenizer (for
example, ``pos_tag`` and ``spell`` take newmm tokens as input, and those
tokens are recorded once, not recomputed).

An implementation is picked with ``impl``:

* ``pythainlp``: whatever ``pythainlp`` is importable in this environment
  (the released 5.4.1 in ``.venv``, or a patched checkout in another venv).
* ``rustthainlp``: the Rust ports, once they exist; a task without a port
  raises ``NotImplementedError``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

# A task's output must be JSON-serialisable. Exceptions are recorded as
# {"error": "<ExceptionType>"} so a crash in the reference implementation
# is part of the golden data rather than a hole in it.
Output = Any

_THAI_WORD = re.compile(r"^[ก-ฮะ-ฺเ-๎]+$")

# Cap for spell.correct inputs: each miss costs an edit-distance-2 search,
# which is slow in Python. Unique words are taken in corpus order.
SPELL_MAX_WORDS = 5000


@dataclass(frozen=True)
class Task:
    name: str
    description: str
    make_inputs: Callable[[list[str]], list[Any]]
    get_impl: Callable[[str], Callable[[Any], Output]]
    # Optional: extra data stored per record, such as frequency ties.
    annotate: Callable[[Any, Output], dict[str, Any]] | None = None

    @property
    def inputs_are_posts(self) -> bool:
        """True when input i is simply post i (not stored in the golden file)."""
        return self.make_inputs is _posts


def _posts(posts: list[str]) -> list[str]:
    return list(posts)


def _newmm_tokens(posts: list[str]) -> list[list[str]]:
    from pythainlp.tokenize import word_tokenize

    return [word_tokenize(p, engine="newmm") for p in posts]


def _spell_words(posts: list[str]) -> list[str]:
    from pythainlp.tokenize import word_tokenize

    seen: dict[str, None] = {}
    for p in posts:
        for w in word_tokenize(p, engine="newmm"):
            if _THAI_WORD.match(w) and w not in seen:
                seen[w] = None
                if len(seen) >= SPELL_MAX_WORDS:
                    return list(seen)
    return list(seen)


def _rust(name: str) -> Callable[[Any], Output]:
    try:
        import rustthainlp  # noqa: F401
    except ImportError as e:
        raise NotImplementedError(
            "rustthainlp is not built in this environment"
        ) from e
    fn = getattr(rustthainlp, name, None)
    if fn is None:
        raise NotImplementedError(f"rustthainlp has no port of {name} yet")
    return fn


# --- implementations -------------------------------------------------------


def _impl_longest(impl: str) -> Callable[[str], Output]:
    if impl == "rustthainlp":
        return _rust("longest")
    from pythainlp.tokenize.longest import segment

    return segment


def _impl_etcc(impl: str) -> Callable[[str], Output]:
    if impl == "rustthainlp":
        return _rust("etcc")
    from pythainlp.tokenize import subword_tokenize

    return lambda text: subword_tokenize(text, engine="etcc")


def _impl_pos_tag(impl: str) -> Callable[[list[str]], Output]:
    if impl == "rustthainlp":
        return _rust("pos_tag")
    from pythainlp.tag import pos_tag

    # Default engine and corpus: perceptron + orchid, which includes the
    # ORCHID pre-processing (space -> <space>, etc.) and post-processing.
    def run(words: list[str]) -> Output:
        return [list(t) for t in pos_tag(words, engine="perceptron", corpus="orchid")]

    return run


def _impl_han_solo(impl: str) -> Callable[[str], Output]:
    if impl == "rustthainlp":
        return _rust("han_solo")
    from pythainlp.tokenize import subword_tokenize

    return lambda text: subword_tokenize(text, engine="han_solo")


def _impl_crfcut(impl: str) -> Callable[[str], Output]:
    if impl == "rustthainlp":
        return _rust("crfcut")
    from pythainlp.tokenize import sent_tokenize

    return lambda text: sent_tokenize(text, engine="crfcut")


def _impl_spell(impl: str) -> Callable[[str], Output]:
    if impl == "rustthainlp":
        return _rust("spell_correct")
    from pythainlp.spell import correct

    return lambda word: correct(word, engine="pn")


def _spell_ties(word: str, output: Output) -> dict[str, Any]:
    """Flag words whose best candidates tie on frequency.

    ``NorvigSpellChecker.spell`` gathers candidates in a ``set`` and then
    sorts them by frequency with a stable sort, so among candidates of equal
    frequency the winner follows set iteration order, which depends on
    PYTHONHASHSEED. For such words the golden file stores every tied
    candidate and the comparison accepts any of them.
    """
    from pythainlp.spell.core import default_spell_checker

    checker = default_spell_checker()
    cands = checker.spell(word)
    if not cands:
        return {}
    top = checker.freq(cands[0])
    tied = sorted(c for c in cands if checker.freq(c) == top)
    if len(tied) > 1:
        return {"tied": tied}
    return {}


TASKS: dict[str, Task] = {
    t.name: t
    for t in [
        Task(
            "longest",
            "pythainlp.tokenize.longest.segment(post), default dictionary",
            _posts,
            _impl_longest,
        ),
        Task(
            "etcc",
            'subword_tokenize(post, engine="etcc")',
            _posts,
            _impl_etcc,
        ),
        Task(
            "pos_tag",
            'pos_tag(newmm tokens of post, engine="perceptron", corpus="orchid")',
            _newmm_tokens,
            _impl_pos_tag,
        ),
        Task(
            "han_solo",
            'subword_tokenize(post, engine="han_solo")',
            _posts,
            _impl_han_solo,
        ),
        Task(
            "crfcut",
            'sent_tokenize(post, engine="crfcut")',
            _posts,
            _impl_crfcut,
        ),
        Task(
            "spell",
            f'spell.correct(word, engine="pn") for the first {SPELL_MAX_WORDS} '
            "unique Thai newmm tokens",
            _spell_words,
            _impl_spell,
            _spell_ties,
        ),
    ]
}


def call(fn: Callable[[Any], Output], arg: Any) -> Output:
    """Call ``fn``, turning an exception into a recorded error value."""
    try:
        return fn(arg)
    except Exception as e:  # noqa: BLE001 - errors are data here
        return {"error": type(e).__name__}
