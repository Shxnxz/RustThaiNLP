"""Load the wisesight-sentiment corpus (Thai social media posts).

The corpus is pinned to one commit of
https://github.com/PyThaiNLP/wisesight-sentiment (CC0-1.0) and checked by
SHA-256, so every run of the harness sees exactly the same text.

Usage:
    python -m harness.corpus          # download (if needed) and verify
"""

from __future__ import annotations

import hashlib
import urllib.request
from pathlib import Path

COMMIT = "c1d063649abc3a6870b5fd1aae26cd1c64bdde7b"
BASE_URL = (
    f"https://raw.githubusercontent.com/PyThaiNLP/wisesight-sentiment/{COMMIT}"
)

# File order defines post ids: neg, neu, pos, q, one post per line.
FILES: dict[str, str] = {
    "neg.txt": "a58220b2221cc51e2072e676329b6a2249046ccc2e5692e53636430eaee82690",
    "neu.txt": "afe5cb9b3d09cff1ae482826e1aeebba402c602f451dc7d5198a725c1bcd44e3",
    "pos.txt": "a118567bfbf9e1aae0fcd621235a4b27319945746907c790cc6957aacab6a0a1",
    "q.txt": "446b7f2df273f4ab2037ad31e2576d8c0be6858b2ade9477d90a8fd8e0bb9f8a",
}

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(data_dir: Path = DATA_DIR) -> None:
    """Download any missing corpus file and verify all checksums."""
    data_dir.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        path = data_dir / name
        if not path.exists():
            print(f"downloading {name}")
            with urllib.request.urlopen(f"{BASE_URL}/{name}") as resp:
                path.write_bytes(resp.read())
        actual = _sha256(path)
        if actual != digest:
            raise RuntimeError(
                f"{path}: sha256 {actual} does not match pinned {digest}"
            )


def load_posts(data_dir: Path = DATA_DIR) -> list[str]:
    """Return every post of the corpus, in a fixed order.

    Each line is one post. Only the line break is removed; all other
    characters (spaces, emoji, URLs) are kept as they are.
    """
    fetch(data_dir)
    posts: list[str] = []
    for name in FILES:
        text = (data_dir / name).read_text(encoding="utf-8")
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        posts.extend(lines)
    return posts


if __name__ == "__main__":
    posts = load_posts()
    chars = sum(len(p) for p in posts)
    print(f"{len(posts)} posts, {chars} characters, verified at {COMMIT[:7]}")
