"""Bangun indeks terbalik utama dari korpus (PRD §6.2).

    python scripts/build_index.py

Keluaran: data/index/default.json (di-commit; dimuat oleh API di Vercel).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ir.corpus import (  # noqa: E402
    CORPUS_PATH,
    DEFAULT_INDEX_PATH,
    build_index,
    file_sha256,
    load_corpus,
)


def main() -> None:
    t0 = time.perf_counter()
    corpus = load_corpus()
    index = build_index(corpus, corpus_sha256=file_sha256(CORPUS_PATH))
    index.save(DEFAULT_INDEX_PATH)
    size_kb = DEFAULT_INDEX_PATH.stat().st_size / 1024
    print(
        f"{index.N} dokumen, {len(index.postings)} istilah, avgdl {index.avgdl:.2f}, "
        f"{sum(len(p) for p in index.postings.values())} postings"
    )
    print(f"-> {DEFAULT_INDEX_PATH.name} ({size_kb:.0f} KB) dalam {time.perf_counter() - t0:.2f} s")


if __name__ == "__main__":
    main()
