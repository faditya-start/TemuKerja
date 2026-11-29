"""Pembungkus stemmer PySastrawi (algoritma Nazief-Adriani diperluas / ECS).

Stemmer Sastrawi lambat bila dipanggil berulang, jadi hasil per kata di-cache.
stem_exceptions.txt memperbaiki over-stemming: `kata` = jangan di-stem,
`kata stem` = paksa stem tertentu (mis. pengecekan -> cek, bukan "kece").
"""

from __future__ import annotations

from functools import lru_cache

from ir.config import RESOURCES_DIR


@lru_cache(maxsize=1)
def _stemmer():
    from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

    return StemmerFactory().create_stemmer()


@lru_cache(maxsize=1)
def stem_exceptions() -> dict[str, str]:
    """Peta kata -> stem paksa (kata tanpa stem dipetakan ke dirinya sendiri)."""
    table: dict[str, str] = {}
    path = RESOURCES_DIR / "stem_exceptions.txt"
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("#", 1)[0].split()
        if parts:
            word = parts[0].lower()
            table[word] = parts[1].lower() if len(parts) > 1 else word
    return table


@lru_cache(maxsize=50_000)
def stem(word: str) -> str:
    override = stem_exceptions().get(word)
    if override is not None:
        return override
    return _stemmer().stem(word) or word
