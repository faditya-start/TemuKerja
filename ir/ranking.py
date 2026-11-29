"""Pengurutan, Top-k, dan tie-breaking deterministik (PRD §6.6).

Urutan kunci:
  (a) skor dibulatkan 6 desimal, menurun
  (b) jumlah istilah query berbeda yang cocok, menurun
  (c) posted_at terbaru
  (d) doc_id naik
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

ROUND = 6


@dataclass
class RankedDoc:
    rank: int
    doc_id: str
    score: float
    matched_terms: list[str]
    tie: bool = False
    # Aturan (b/c/d) yang menempatkan dokumen ini setelah dokumen seri sebelumnya.
    tie_break: str | None = None


def rank_documents(
    scores: Mapping[str, float],
    matched: Mapping[str, Sequence[str]],
    posted_at: Mapping[str, str],
    k: int | None = None,
    allowed: set[str] | None = None,
) -> tuple[list[RankedDoc], int]:
    """Return (Top-k dokumen terurut, jumlah total dokumen yang lolos filter).

    `allowed` (filter UI) membatasi kandidat setelah penilaian: skor tidak berubah.
    """
    docs = [d for d, s in scores.items() if s > 0 and (allowed is None or d in allowed)]

    def n_matched(d: str) -> int:
        return len(set(matched.get(d, ())))

    # Sort bertahap yang stabil: kunci terakhir lebih dulu.
    docs.sort()  # (d)
    docs.sort(key=lambda d: posted_at.get(d, ""), reverse=True)  # (c)
    docs.sort(key=n_matched, reverse=True)  # (b)
    docs.sort(key=lambda d: round(scores[d], ROUND), reverse=True)  # (a)

    ranked = [
        RankedDoc(rank=i, doc_id=d, score=scores[d], matched_terms=list(matched.get(d, ())))
        for i, d in enumerate(docs, start=1)
    ]
    for prev, cur in zip(ranked, ranked[1:], strict=False):
        if round(prev.score, ROUND) == round(cur.score, ROUND):
            prev.tie = cur.tie = True
            if n_matched(prev.doc_id) != n_matched(cur.doc_id):
                cur.tie_break = "b"
            elif posted_at.get(prev.doc_id, "") != posted_at.get(cur.doc_id, ""):
                cur.tie_break = "c"
            else:
                cur.tie_break = "d"
    total = len(ranked)
    return (ranked[:k] if k else ranked), total
