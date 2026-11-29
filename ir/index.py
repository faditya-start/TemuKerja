"""Indeks terbalik (PRD §6.2): term -> {doc_id: tf}, df, panjang dokumen, avgdl.

Ketiga model (Boolean, VSM, BM25) memakai indeks yang sama sehingga perbedaan
hasil murni berasal dari model, bukan dari data.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

FORMAT_VERSION = 1


class IndexMismatchError(RuntimeError):
    """Indeks dibangun dari korpus yang berbeda (corpus_sha256 tidak cocok)."""


@dataclass
class InvertedIndex:
    postings: dict[str, dict[str, int]]
    df: dict[str, int]
    doc_len: dict[str, int]
    doc_max_tf: dict[str, int]
    doc_ids: list[str]
    meta: dict = field(default_factory=dict)

    @property
    def N(self) -> int:  # noqa: N802 — notasi standar IR
        return len(self.doc_ids)

    @property
    def avgdl(self) -> float:
        return sum(self.doc_len.values()) / self.N if self.N else 0.0

    @property
    def vocabulary(self) -> list[str]:
        return sorted(self.postings)

    @classmethod
    def build(cls, docs: Mapping[str, Sequence[str]], meta: dict | None = None) -> InvertedIndex:
        """`docs`: doc_id -> daftar istilah hasil preprocessing (urutan dipertahankan)."""
        postings: dict[str, dict[str, int]] = {}
        doc_len: dict[str, int] = {}
        doc_max_tf: dict[str, int] = {}
        for doc_id in sorted(docs):
            counts = Counter(docs[doc_id])
            doc_len[doc_id] = sum(counts.values())
            doc_max_tf[doc_id] = max(counts.values(), default=0)
            for term, tf in counts.items():
                postings.setdefault(term, {})[doc_id] = tf
        postings = {t: postings[t] for t in sorted(postings)}
        df = {t: len(p) for t, p in postings.items()}
        return cls(postings, df, doc_len, doc_max_tf, sorted(docs), dict(meta or {}))

    # --- persistensi -----------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "format_version": FORMAT_VERSION,
            "meta": self.meta,
            "doc_ids": self.doc_ids,
            "doc_len": self.doc_len,
            "doc_max_tf": self.doc_max_tf,
            "postings": self.postings,
        }

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(self.to_dict(), ensure_ascii=False, separators=(",", ":"))
        path.write_text(text + "\n", encoding="utf-8", newline="\n")

    @classmethod
    def load(cls, path: Path, expected_corpus_sha256: str | None = None) -> InvertedIndex:
        data = json.loads(path.read_text(encoding="utf-8"))
        meta = data.get("meta", {})
        if expected_corpus_sha256 and meta.get("corpus_sha256") != expected_corpus_sha256:
            raise IndexMismatchError(
                f"Indeks {path.name} dibangun dari korpus lain "
                f"({meta.get('corpus_sha256')!s:.12} != {expected_corpus_sha256:.12}). "
                "Jalankan: python scripts/build_index.py"
            )
        postings = data["postings"]
        return cls(
            postings=postings,
            df={t: len(p) for t, p in postings.items()},
            doc_len=data["doc_len"],
            doc_max_tf=data["doc_max_tf"],
            doc_ids=data["doc_ids"],
            meta=meta,
        )
