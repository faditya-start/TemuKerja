r"""Okapi BM25 (PRD §6.5). Ditulis sendiri, Python murni.

    idf(t)     = ln(1 + (N − df + 0,5) / (df + 0,5))
    score(q,d) = Σ_{t∈q} idf(t) · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl))

Istilah query yang berulang dihitung per kemunculan (kontribusinya dikalikan qtf).
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from ir.index import InvertedIndex
from ir.vsm import fmt


@dataclass(frozen=True)
class BM25Config:
    k1: float = 1.5
    b: float = 0.75

    def key(self) -> str:
        return f"k1={self.k1},b={self.b}"


class BM25Model:
    name = "bm25"

    def __init__(self, index: InvertedIndex, config: BM25Config | None = None) -> None:
        self.index = index
        self.config = config or BM25Config()
        n = index.N
        self.idf: dict[str, float] = {
            t: math.log(1.0 + (n - df + 0.5) / (df + 0.5)) for t, df in index.df.items()
        }
        self.avgdl = index.avgdl

    def _length_norm(self, doc_id: str) -> float:
        """k1·(1 − b + b·|d|/avgdl) — bagian penyebut yang bergantung panjang dokumen."""
        k1, b = self.config.k1, self.config.b
        ratio = self.index.doc_len[doc_id] / self.avgdl if self.avgdl else 0.0
        return k1 * (1.0 - b + b * ratio)

    def term_score(self, term: str, tf: int, doc_id: str) -> float:
        if tf <= 0:
            return 0.0
        k1 = self.config.k1
        return self.idf[term] * tf * (k1 + 1.0) / (tf + self._length_norm(doc_id))

    def score(self, query_terms: Sequence[str]) -> dict[str, float]:
        counts = Counter(t for t in query_terms if t in self.idf)
        acc: dict[str, float] = {}
        for term, qtf in counts.items():
            for doc_id, tf in self.index.postings[term].items():
                acc[doc_id] = acc.get(doc_id, 0.0) + qtf * self.term_score(term, tf, doc_id)
        return {d: s for d, s in acc.items() if s > 0}

    def contributions(self, query_terms: Sequence[str], doc_id: str) -> dict[str, float]:
        counts = Counter(t for t in query_terms if t in self.idf)
        out = {}
        for term, qtf in counts.items():
            tf = self.index.postings[term].get(doc_id, 0)
            value = qtf * self.term_score(term, tf, doc_id)
            if value > 0:
                out[term] = value
        return out

    def explain(self, query_terms: Sequence[str], doc_ids: Sequence[str]) -> dict:
        idx = self.index
        k1, b = self.config.k1, self.config.b
        counts = Counter(t for t in query_terms if t in self.idf)
        terms = [
            {"term": t, "df": idx.df[t], "idf": self.idf[t], "qtf": c} for t, c in counts.items()
        ]
        docs = []
        for d in doc_ids:
            dl = idx.doc_len.get(d, 0)
            norm = self._length_norm(d) if d in idx.doc_len else 0.0
            rows = []
            for t, qtf in counts.items():
                tf = idx.postings[t].get(d, 0)
                denom = tf + norm
                contrib = qtf * self.term_score(t, tf, d)
                rows.append(
                    {
                        "term": t,
                        "tf": tf,
                        "qtf": qtf,
                        "idf": self.idf[t],
                        "numerator": tf * (k1 + 1.0),
                        "denominator": denom,
                        "contribution": contrib,
                        "formula": (
                            f"{fmt(self.idf[t])} × {tf}×{k1 + 1:g} / ({tf} + {fmt(norm)})"
                            f" = {fmt(contrib)}"
                        ),
                    }
                )
            score = sum(r["contribution"] for r in rows)
            docs.append(
                {
                    "doc_id": d,
                    "length": dl,
                    "length_ratio": dl / self.avgdl if self.avgdl else 0.0,
                    "length_norm": norm,
                    "terms": rows,
                    "score": score,
                    "formula": " + ".join(fmt(r["contribution"]) for r in rows)
                    + f" = {fmt(score)}",
                }
            )
        ranked = sorted(docs, key=lambda x: (-round(x["score"], 6), x["doc_id"]))
        for r, doc in enumerate(ranked, start=1):
            doc["rank"] = r
        return {
            "model": "bm25",
            "k1": k1,
            "b": b,
            "N": idx.N,
            "avgdl": self.avgdl,
            "query_terms": list(query_terms),
            "ignored_terms": [t for t in query_terms if t not in self.idf],
            "terms": terms,
            "docs": docs,
        }
