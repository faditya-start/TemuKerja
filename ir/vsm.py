r"""Vector Space Model: TF-IDF + Cosine Similarity (PRD §6.4). Ditulis sendiri, Python murni.

tf(t,d)  = jumlah kemunculan t di d                  (varian: log, binary, aug)
idf(t)   = log10(N / df(t))                          (varian: smooth, none)
w(t,d)   = tf(t,d) · idf(t)
cos(q,d) = Σ_t w(t,q)·w(t,d) / (‖q‖ · ‖d‖)
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from ir.index import InvertedIndex

TFScheme = Literal["raw", "log", "binary", "aug"]
IDFScheme = Literal["log", "smooth", "none"]


def fmt(x: float) -> str:
    """Angka 6 desimal dengan koma desimal (gaya Indonesia) untuk string rumus."""
    return f"{x:.6f}".replace(".", ",")


@dataclass(frozen=True)
class VSMConfig:
    tf: TFScheme = "raw"
    idf: IDFScheme = "log"

    def key(self) -> str:
        return f"tf={self.tf},idf={self.idf}"


class VSMModel:
    name = "vsm"

    def __init__(self, index: InvertedIndex, config: VSMConfig | None = None) -> None:
        self.index = index
        self.config = config or VSMConfig()
        self.idf: dict[str, float] = {t: self.idf_weight(df, index.N) for t, df in index.df.items()}
        # ‖d‖ diprakomputasi sekali: √Σ_t w(t,d)²
        sq: dict[str, float] = dict.fromkeys(index.doc_ids, 0.0)
        for term, plist in index.postings.items():
            idf = self.idf[term]
            for doc_id, tf in plist.items():
                w = self.tf_weight(tf, index.doc_max_tf[doc_id]) * idf
                sq[doc_id] += w * w
        self.doc_norm: dict[str, float] = {d: math.sqrt(v) for d, v in sq.items()}

    # --- komponen bobot -------------------------------------------------------------
    def tf_weight(self, tf: int, max_tf: int) -> float:
        if tf <= 0:
            return 0.0
        scheme = self.config.tf
        if scheme == "raw":
            return float(tf)
        if scheme == "log":
            return 1.0 + math.log10(tf)
        if scheme == "binary":
            return 1.0
        return 0.5 + 0.5 * tf / max_tf  # aug

    def idf_weight(self, df: int, n: int) -> float:
        scheme = self.config.idf
        if scheme == "log":
            return math.log10(n / df)
        if scheme == "smooth":
            return math.log10((n + 1) / (df + 1)) + 1.0
        return 1.0

    def query_weights(self, query_terms: Sequence[str]) -> dict[str, float]:
        """w(t,q) untuk istilah query yang ada di kosakata (istilah OOV diabaikan)."""
        counts = Counter(t for t in query_terms if t in self.idf)
        if not counts:
            return {}
        max_tf = max(counts.values())
        return {t: self.tf_weight(c, max_tf) * self.idf[t] for t, c in counts.items()}

    def doc_weight(self, term: str, doc_id: str) -> float:
        tf = self.index.postings.get(term, {}).get(doc_id, 0)
        return self.tf_weight(tf, self.index.doc_max_tf[doc_id]) * self.idf.get(term, 0.0)

    # --- skor ------------------------------------------------------------------------
    def score(self, query_terms: Sequence[str]) -> dict[str, float]:
        """Cosine untuk semua dokumen yang memuat ≥1 istilah query; skor 0 dibuang.

        Term-at-a-time: hanya postings istilah query yang dikunjungi.
        """
        wq = self.query_weights(query_terms)
        q_norm = math.sqrt(sum(w * w for w in wq.values()))
        if q_norm == 0:
            return {}
        acc: dict[str, float] = {}
        for term, w_q in wq.items():
            idf = self.idf[term]
            for doc_id, tf in self.index.postings[term].items():
                w_d = self.tf_weight(tf, self.index.doc_max_tf[doc_id]) * idf
                acc[doc_id] = acc.get(doc_id, 0.0) + w_q * w_d
        out = {}
        for doc_id, dot in acc.items():
            norm_d = self.doc_norm[doc_id]
            if dot > 0 and norm_d > 0:
                out[doc_id] = dot / (q_norm * norm_d)
        return out

    def contributions(self, query_terms: Sequence[str], doc_id: str) -> dict[str, float]:
        """contrib(t) = w(t,q)·w(t,d) / (‖q‖·‖d‖); jumlahnya = skor cosine."""
        wq = self.query_weights(query_terms)
        q_norm = math.sqrt(sum(w * w for w in wq.values()))
        norm_d = self.doc_norm.get(doc_id, 0.0)
        if q_norm == 0 or norm_d == 0:
            return {}
        out = {}
        for term, w_q in wq.items():
            value = w_q * self.doc_weight(term, doc_id) / (q_norm * norm_d)
            if value > 0:
                out[term] = value
        return out

    # --- penjelasan langkah demi langkah (halaman Hitung Manual) -----------------------
    def explain(self, query_terms: Sequence[str], doc_ids: Sequence[str]) -> dict:
        idx = self.index
        q_counts = Counter(t for t in query_terms if t in self.idf)
        wq = self.query_weights(query_terms)
        q_norm = math.sqrt(sum(w * w for w in wq.values()))

        ordered_terms = list(dict.fromkeys(t for t in query_terms if t in self.idf))
        for d in doc_ids:
            doc_terms = sorted(t for t in idx.postings if d in idx.postings[t])  # noqa: B023
            ordered_terms += [t for t in doc_terms if t not in ordered_terms]

        terms = [
            {
                "term": t,
                "df": idx.df[t],
                "idf": self.idf[t],
                "tf_q": q_counts.get(t, 0),
                "w_q": wq.get(t, 0.0),
                "in_query": t in wq,
            }
            for t in ordered_terms
        ]

        docs = []
        for d in doc_ids:
            tf = {t: p[d] for t, p in idx.postings.items() if d in p}
            weights = {t: self.doc_weight(t, d) for t in tf}
            products = {t: wq[t] * weights.get(t, 0.0) for t in wq}
            dot = sum(products.values())
            norm_d = self.doc_norm.get(d, 0.0)
            cosine = dot / (q_norm * norm_d) if q_norm and norm_d else 0.0
            dot_terms = " + ".join(f"{fmt(wq[t])}×{fmt(weights.get(t, 0.0))}" for t in wq)
            docs.append(
                {
                    "doc_id": d,
                    "length": idx.doc_len.get(d, 0),
                    "tf": tf,
                    "weights": weights,
                    "products": products,
                    "dot": dot,
                    "dot_formula": f"{dot_terms} = {fmt(dot)}" if wq else "0",
                    "norm_d": norm_d,
                    "norm_q": q_norm,
                    "cosine": cosine,
                    "formula": f"{fmt(dot)} / ({fmt(q_norm)} × {fmt(norm_d)}) = {fmt(cosine)}",
                }
            )
        ranked = sorted(docs, key=lambda x: (-round(x["cosine"], 6), x["doc_id"]))
        for r, doc in enumerate(ranked, start=1):
            doc["rank"] = r
        return {
            "model": "vsm",
            "config": {"tf": self.config.tf, "idf": self.config.idf},
            "N": idx.N,
            "query_terms": list(query_terms),
            "ignored_terms": [t for t in query_terms if t not in self.idf],
            "norm_q": q_norm,
            "terms": terms,
            "docs": docs,
        }
