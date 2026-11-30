"""Fasad mesin pencari: korpus + indeks + model -> respons siap-JSON (PRD §11).

Dipakai oleh api/index.py. Dimuat sekali per instance (cold start Vercel).
"""

from __future__ import annotations

import csv
import json
import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from ir.bm25 import BM25Config, BM25Model
from ir.boolean import boolean_search
from ir.config import EVAL_DIR, PROCESSED_DIR, RAW_DIR, RESOURCES_DIR, RESULTS_DIR
from ir.corpus import CORPUS_PATH, DEFAULT_INDEX_PATH, file_sha256, load_corpus
from ir.index import InvertedIndex
from ir.preprocess import analyze
from ir.ranking import rank_documents
from ir.snippet import make_snippet
from ir.vsm import VSMModel

METHODS = ("boolean", "vsm", "bm25")


class SearchError(ValueError):
    """Kesalahan yang ditampilkan ke pengguna (dipetakan ke HTTP 4xx oleh API)."""

    def __init__(self, code: str, message: str, position: int | None = None, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.position, self.status = code, message, position, status


@dataclass
class Filters:
    bidang: list[str] = field(default_factory=list)
    job_type: str | None = None
    education: str | None = None
    location: str | None = None

    def is_empty(self) -> bool:
        return not (self.bidang or self.job_type or self.education or self.location)


def _read_json(path: Path) -> dict | list | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _norm_query(q: str) -> str:
    return " ".join(q.lower().split())


class SearchEngine:
    def __init__(self, corpus_path: Path = CORPUS_PATH, index_path: Path = DEFAULT_INDEX_PATH):
        t0 = time.perf_counter()
        self.corpus = load_corpus(corpus_path)
        self.docs = {d["doc_id"]: d for d in self.corpus}
        self.corpus_sha256 = file_sha256(corpus_path)
        self.index = InvertedIndex.load(index_path, expected_corpus_sha256=self.corpus_sha256)
        self.vsm = VSMModel(self.index)
        self.bm25 = BM25Model(self.index)
        self.posted_at = {d: doc["posted_at"] for d, doc in self.docs.items()}
        bidang_map = _read_json(RESOURCES_DIR / "bidang_map.json") or {"bidang": {}}
        self.bidang_labels = {c: b["label"] for c, b in bidang_map["bidang"].items()}
        self._load_eval()
        analyze("pelayanan gudang")  # muat kamus Sastrawi saat cold start, bukan di query pertama
        self.load_ms = (time.perf_counter() - t0) * 1000

    # --- data evaluasi (opsional; ada setelah M7) ------------------------------------
    def _load_eval(self) -> None:
        self.queries = _read_csv(EVAL_DIR / "queries.csv")
        self._query_lookup: dict[str, str] = {}
        for q in self.queries:
            self._query_lookup[_norm_query(q.get("query", ""))] = q["query_id"]
            if q.get("boolean_query"):
                self._query_lookup[_norm_query(q["boolean_query"])] = q["query_id"]
        self.qrels: dict[str, dict[str, dict]] = {}
        for row in _read_csv(EVAL_DIR / "qrels.csv"):
            self.qrels.setdefault(row["query_id"], {})[row["doc_id"]] = {
                "grade": int(row["grade"]),
                "verified": row.get("verified", "").lower() == "true",
            }

    def relevance_for(self, query: str) -> tuple[str | None, dict[str, dict]]:
        qid = self._query_lookup.get(_norm_query(query))
        return qid, (self.qrels.get(qid, {}) if qid else {})

    # --- util -------------------------------------------------------------------------
    def _allowed(self, filters: Filters | None) -> set[str] | None:
        if not filters or filters.is_empty():
            return None
        loc = (filters.location or "").lower()
        return {
            d
            for d, doc in self.docs.items()
            if (not filters.bidang or doc["bidang"] in filters.bidang)
            and (not filters.job_type or doc["job_type"] == filters.job_type)
            and (not filters.education or doc["education"] == filters.education)
            and (not loc or loc in doc["location"].lower())
        }

    def _doc_summary(self, doc_id: str) -> dict:
        d = self.docs[doc_id]
        return {
            "doc_id": doc_id,
            "title": d["title"],
            "company": d["company"],
            "location": d["location"],
            "bidang": d["bidang"],
            "bidang_label": self.bidang_labels.get(d["bidang"], d["bidang"]),
            "job_type": d["job_type"],
            "education": d["education"],
            "experience": d["experience"],
            "salary": d["salary"] or None,
            "posted_at": d["posted_at"],
        }

    def _model(self, method: str) -> VSMModel | BM25Model:
        return self.vsm if method == "vsm" else self.bm25

    # --- pencarian --------------------------------------------------------------------
    def search(
        self, query: str, method: str = "vsm", k: int = 10, filters: Filters | None = None
    ) -> dict:
        if method not in METHODS:
            raise SearchError("VALIDATION", f"Metode tidak dikenal: {method}", status=422)
        if not query.strip():
            raise SearchError("EMPTY_QUERY", "Query kosong. Ketik kata kunci lowongan.")
        t0 = time.perf_counter()
        analysis = analyze(query)
        allowed = self._allowed(filters)
        _, rel = self.relevance_for(query)
        boolean_info = None

        if method == "boolean":
            from ir.boolean import BooleanSyntaxError, EmptyQueryError

            try:
                br = boolean_search(query, self.index)
            except BooleanSyntaxError as e:
                raise SearchError("BOOLEAN_SYNTAX", e.message, e.position) from e
            except EmptyQueryError as e:
                raise SearchError("EMPTY_QUERY", str(e)) from e
            matched_ids = [d for d in br.doc_ids if allowed is None or d in allowed]
            positive = set(br.positive_terms)
            results = []
            for i, doc_id in enumerate(matched_ids[:k], start=1):
                doc_terms = {t for t in positive if doc_id in self.index.postings.get(t, {})}
                results.append(
                    self._result_row(i, doc_id, None, sorted(doc_terms), None, positive, rel)
                )
            boolean_info = {
                "postfix": br.postfix,
                "warnings": br.warnings,
                "positive_terms": br.positive_terms,
                "negative_terms": br.negative_terms,
            }
            total = len(matched_ids)
            query_terms = br.positive_terms
        else:
            query_terms = analysis.terms
            if not query_terms:
                raise SearchError(
                    "EMPTY_QUERY",
                    "Semua kata di query terbuang saat preprocessing (stopword). "
                    "Coba kata kunci yang lebih spesifik.",
                )
            model = self._model(method)
            scores = model.score(query_terms)
            qset = set(query_terms)
            matched = {d: [t for t in qset if d in self.index.postings.get(t, {})] for d in scores}
            ranked, total = rank_documents(scores, matched, self.posted_at, k=k, allowed=allowed)
            results = []
            for r in ranked:
                contrib = model.contributions(query_terms, r.doc_id)
                term_contrib = [
                    {"term": t, "value": v} for t, v in sorted(contrib.items(), key=lambda x: -x[1])
                ]
                row = self._result_row(
                    r.rank, r.doc_id, r.score, sorted(r.matched_terms), term_contrib, qset, rel
                )
                row["tie"], row["tie_break"] = r.tie, r.tie_break
                results.append(row)

        a = analysis
        return {
            "query": query,
            "method": method,
            "k": k,
            "total_matches": total,
            "took_ms": round((time.perf_counter() - t0) * 1000, 2),
            "query_analysis": {
                "original": a.original,
                "tokens": a.tokens,
                "removed_stopwords": a.removed_stopwords,
                "stems": a.stems,
                "normalization_hits": a.normalization_hits,
                "terms": a.terms,
                "ignored_terms": [t for t in a.terms if t not in self.index.df],
            },
            "boolean": boolean_info,
            "results": results,
        }

    def _result_row(
        self,
        rank: int,
        doc_id: str,
        score: float | None,
        matched: list[str],
        term_contrib: list[dict] | None,
        highlight_terms: set[str],
        rel: dict[str, dict],
    ) -> dict:
        doc = self.docs[doc_id]
        return {
            "rank": rank,
            **self._doc_summary(doc_id),
            "score": score,
            "tie": False,
            "tie_break": None,
            "matched_terms": matched,
            "term_contrib": term_contrib,
            "snippet": make_snippet(doc["description"], highlight_terms),
            "relevance": rel.get(doc_id) if rel else None,
        }

    def compare(self, query: str, k: int = 10, boolean_query: str | None = None) -> dict:
        out: dict = {"query": query, "k": k, "methods": {}}
        for method in METHODS:
            q = boolean_query if (method == "boolean" and boolean_query) else query
            try:
                out["methods"][method] = self.search(q, method, k)
            except SearchError as e:
                out["methods"][method] = {"error": {"code": e.code, "message": e.message}}
        ranked = {
            m: [r["doc_id"] for r in res.get("results", [])] for m, res in out["methods"].items()
        }
        sets = {m: set(v) for m, v in ranked.items()}
        out["overlap"] = {
            "all": sorted(sets["boolean"] & sets["vsm"] & sets["bm25"]),
            "vsm_bm25": sorted(sets["vsm"] & sets["bm25"]),
            "boolean_vsm": sorted(sets["boolean"] & sets["vsm"]),
            "boolean_bm25": sorted(sets["boolean"] & sets["bm25"]),
            "only": {
                m: sorted(s - set().union(*(sets[o] for o in sets if o != m)))
                for m, s in sets.items()
            },
        }
        out["kendall_tau_vsm_bm25"] = _kendall_tau(ranked["vsm"], ranked["bm25"])
        return out

    def explain(
        self,
        query: str,
        doc_ids: Sequence[str],
        model: str = "vsm",
        k1: float | None = None,
        b: float | None = None,
    ) -> dict:
        """Rincian perhitungan. k1/b opsional untuk slider BM25 di halaman Hitung Manual."""
        if model not in ("vsm", "bm25"):
            raise SearchError("VALIDATION", "model harus 'vsm' atau 'bm25'", status=422)
        if not 1 <= len(doc_ids) <= 5:
            raise SearchError("VALIDATION", "Pilih 1 sampai 5 dokumen.", status=422)
        unknown = [d for d in doc_ids if d not in self.docs]
        if unknown:
            raise SearchError(
                "NOT_FOUND", f"Dokumen tidak ditemukan: {', '.join(unknown)}", status=404
            )
        qterms = analyze(query).terms
        if not qterms:
            raise SearchError("EMPTY_QUERY", "Query kosong setelah preprocessing.")
        scorer = self._model(model)
        if model == "bm25" and (k1 is not None or b is not None):
            cfg = BM25Config(
                k1=self.bm25.config.k1 if k1 is None else k1,
                b=self.bm25.config.b if b is None else b,
            )
            scorer = BM25Model(self.index, cfg)
        result = scorer.explain(qterms, list(doc_ids))
        engine_scores = scorer.score(qterms)
        key = "cosine" if model == "vsm" else "score"
        for d in result["docs"]:
            d["title"] = self.docs[d["doc_id"]]["title"]
            d["engine_score"] = engine_scores.get(d["doc_id"], 0.0)
            d["matches_engine"] = abs(d["engine_score"] - d[key]) < 1e-9
        return result

    # --- dokumen & statistik ----------------------------------------------------------
    def document(self, doc_id: str) -> dict:
        if doc_id not in self.docs:
            raise SearchError("NOT_FOUND", f"Dokumen {doc_id} tidak ditemukan.", status=404)
        doc = self.docs[doc_id]
        weights = {
            t: self.vsm.doc_weight(t, doc_id)
            for t, plist in self.index.postings.items()
            if doc_id in plist
        }
        top = sorted(weights.items(), key=lambda x: (-x[1], x[0]))[:10]
        return {
            **self._doc_summary(doc_id),
            "skills": [s.strip() for s in doc["skills"].split(",") if s.strip()],
            "description": doc["description"],
            "category_raw": doc["category_raw"],
            "length": self.index.doc_len[doc_id],
            "unique_terms": len(weights),
            "top_terms": [
                {
                    "term": t,
                    "tf": self.index.postings[t][doc_id],
                    "idf": self.vsm.idf[t],
                    "weight": w,
                }
                for t, w in top
            ],
        }

    def documents(self, page: int = 1, size: int = 20, bidang: str | None = None) -> dict:
        ids = [d for d in self.index.doc_ids if not bidang or self.docs[d]["bidang"] == bidang]
        start = (page - 1) * size
        return {
            "page": page,
            "size": size,
            "total": len(ids),
            "items": [self._doc_summary(d) for d in ids[start : start + size]],
        }

    def stats(self) -> dict:
        idx = self.index
        lengths = list(idx.doc_len.values())
        bins = Counter((n // 25) * 25 for n in lengths)
        top_df = sorted(idx.df.items(), key=lambda x: (-x[1], x[0]))[:20]
        raw_samples = _read_json(PROCESSED_DIR / "samples_before_after.json")
        samples = None
        if isinstance(raw_samples, list):
            samples = []
            for sample in raw_samples:
                analysis = sample["analysis"]
                samples.append(
                    {
                        "doc_id": sample["doc_id"],
                        "bidang": sample["bidang"],
                        "title": sample["title"],
                        "raw_text": analysis["original"],
                        "cleaned": analysis["cleaned"],
                        "normalized": analysis["normalized"],
                        "tokens_before_stopword": len(analysis["tokens"]),
                        "removed_stopwords": analysis["removed_stopwords"],
                        "stems": analysis["stems"],
                        "terms": analysis["terms"],
                    }
                )
        return {
            "n_docs": idx.N,
            "vocabulary_size": len(idx.postings),
            "total_postings": sum(len(p) for p in idx.postings.values()),
            "avgdl": idx.avgdl,
            "min_len": min(lengths),
            "max_len": max(lengths),
            "bidang": [
                {"code": c, "label": lbl, "count": sum(1 for d in self.corpus if d["bidang"] == c)}
                for c, lbl in self.bidang_labels.items()
            ],
            "job_type": dict(Counter(d["job_type"] for d in self.corpus).most_common()),
            "education": dict(Counter(d["education"] for d in self.corpus).most_common()),
            "top_locations": dict(Counter(d["location"] for d in self.corpus).most_common(10)),
            "length_histogram": [{"bin": b, "count": bins[b]} for b in sorted(bins)],
            "top_df_terms": [{"term": t, "df": n, "idf": self.vsm.idf[t]} for t, n in top_df],
            "pipeline": _read_json(PROCESSED_DIR / "build_log.json"),
            "source": _read_json(RAW_DIR / "SOURCE.json"),
            "profile": _read_json(PROCESSED_DIR / "profile.json"),
            "samples": samples,
            "corpus_sha256": self.corpus_sha256,
        }

    def evaluation(self) -> dict | None:
        return _read_json(RESULTS_DIR / "evaluation.json")


def _kendall_tau(a: Sequence[str], b: Sequence[str]) -> float | None:
    """Kendall τ pada dokumen yang muncul di kedua daftar (None bila < 2)."""
    common = [d for d in a if d in set(b)]
    if len(common) < 2:
        return None
    pos_b = {d: i for i, d in enumerate(b)}
    concordant = discordant = 0
    for i in range(len(common)):
        for j in range(i + 1, len(common)):
            if pos_b[common[i]] < pos_b[common[j]]:
                concordant += 1
            else:
                discordant += 1
    return (concordant - discordant) / (concordant + discordant)


@lru_cache(maxsize=1)
def get_engine() -> SearchEngine:
    return SearchEngine()
