"""Memuat korpus dan membangun indeks darinya (dipakai skrip, API, dan evaluasi)."""

from __future__ import annotations

import csv
import hashlib
from collections.abc import Sequence
from pathlib import Path

from ir.config import INDEX_DIR, PROCESSED_DIR
from ir.index import InvertedIndex
from ir.preprocess import DEFAULT_OPTIONS, PreprocessOptions, terms

CORPUS_PATH = PROCESSED_DIR / "corpus.csv"
DEFAULT_INDEX_PATH = INDEX_DIR / "default.json"


def load_corpus(path: Path = CORPUS_PATH) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def file_sha256(path: Path = CORPUS_PATH) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_index(
    corpus: Sequence[dict[str, str]],
    options: PreprocessOptions = DEFAULT_OPTIONS,
    corpus_sha256: str | None = None,
) -> InvertedIndex:
    docs = {d["doc_id"]: terms(d["text"], options) for d in corpus}
    meta = {
        "corpus_sha256": corpus_sha256,
        "preprocess": options.key(),
        "n_docs": len(docs),
    }
    index = InvertedIndex.build(docs, meta=meta)
    index.meta["vocabulary_size"] = len(index.postings)
    index.meta["avgdl"] = round(index.avgdl, 4)
    return index
