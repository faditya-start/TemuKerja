"""Daftar stopword gabungan: Indonesia (Sastrawi) + Inggris (scikit-learn) + domain lowongan."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from ir.config import RESOURCES_DIR

STOPWORD_FILES = ("stopwords_id.txt", "stopwords_en.txt", "stopwords_domain.txt")


def read_wordlist(path: Path) -> set[str]:
    """Satu kata per baris; baris kosong dan komentar '#' diabaikan."""
    words = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            words.add(line)
    return words


@lru_cache(maxsize=1)
def get_stopwords() -> frozenset[str]:
    words: set[str] = set()
    for name in STOPWORD_FILES:
        words |= read_wordlist(RESOURCES_DIR / name)
    return frozenset(words)
