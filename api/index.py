"""Entry FastAPI — dijalankan sebagai Vercel Python Function (PRD §11, §15).

Lokal: `uvicorn api.index:app --reload --port 8000` (atau `npm run dev`).
Semua rute berprefiks /api agar path asli tetap terbaca setelah rewrite Vercel.
"""

from __future__ import annotations

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from ir import __version__
from ir.index import IndexMismatchError
from ir.metrics import (
    average_precision,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from ir.preprocess import PreprocessOptions, analyze
from ir.schemas import (
    CompareRequest,
    ExplainRequest,
    MetricsRequest,
    PreprocessRequest,
    SearchRequest,
    SearchResponse,
)
from ir.search import Filters, SearchEngine, SearchError, get_engine
from ir.vsm import fmt

app = FastAPI(
    title="TemuKerja API",
    version=__version__,
    description="Mesin pencari lowongan kerja level pemula: Boolean, VSM (TF-IDF + cosine), BM25.",
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)


def _error(status: int, code: str, message: str, position: int | None = None) -> JSONResponse:
    body: dict = {"code": code, "message": message}
    if position is not None:
        body["position"] = position
    return JSONResponse(status_code=status, content={"error": body})


@app.exception_handler(SearchError)
async def _search_error(_: Request, exc: SearchError) -> JSONResponse:
    return _error(exc.status, exc.code, exc.message, exc.position)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    return _error(422, "VALIDATION", f"{field}: {first.get('msg', 'input tidak valid')}")


@app.exception_handler(IndexMismatchError)
async def _index_error(_: Request, exc: IndexMismatchError) -> JSONResponse:
    return _error(503, "INDEX_NOT_READY", str(exc))


def engine() -> SearchEngine:
    return get_engine()


# --- status & data -------------------------------------------------------------------
@app.get("/api/health")
def health() -> dict[str, object]:
    """Status layanan. Memuat indeks (warm-up) bila belum termuat."""
    e = engine()
    return {
        "status": "ok",
        "version": __version__,
        "index_loaded": True,
        "docs": e.index.N,
        "vocabulary_size": len(e.index.postings),
        "corpus_sha256": e.corpus_sha256,
        "load_ms": round(e.load_ms, 1),
        "has_evaluation": e.evaluation() is not None,
    }


@app.get("/api/stats")
def stats() -> dict:
    return engine().stats()


@app.get("/api/documents")
def documents(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    bidang: str | None = Query(None, max_length=5),
) -> dict:
    return engine().documents(page, size, bidang)


@app.get("/api/documents/{doc_id}")
def document(doc_id: str) -> dict:
    return engine().document(doc_id)


# --- pencarian -----------------------------------------------------------------------
@app.post("/api/search", response_model=SearchResponse)
def search(req: SearchRequest) -> dict:
    f = req.filters
    filters = Filters(f.bidang, f.job_type, f.education, f.location) if f else None
    return engine().search(req.query, req.method, req.k, filters)


@app.post("/api/compare")
def compare(req: CompareRequest) -> dict:
    if not req.query.strip():
        raise SearchError("EMPTY_QUERY", "Query kosong.")
    return engine().compare(req.query, req.k, req.boolean_query)


@app.post("/api/preprocess")
def preprocess(req: PreprocessRequest) -> dict:
    if req.doc_id:
        e = engine()
        if req.doc_id not in e.docs:
            raise SearchError("NOT_FOUND", f"Dokumen {req.doc_id} tidak ditemukan.", status=404)
        text = e.docs[req.doc_id]["text"]
    elif req.text is not None:
        text = req.text
    else:
        raise SearchError("VALIDATION", "Isi `text` atau `doc_id`.", status=422)
    opts = PreprocessOptions(req.clean, req.casefold, req.normalize, req.stopword, req.stem)
    a = analyze(text, opts).to_dict()
    a["counts"] = {
        "chars_original": len(a["original"]),
        "chars_cleaned": len(a["cleaned"]),
        "tokens": len(a["tokens"]),
        "unique_tokens": len(set(a["tokens"])),
        "removed_stopwords": len(a["removed_stopwords"]),
        "terms": len(a["terms"]),
        "unique_terms": len(set(a["terms"])),
        "stemmed": len(a["stems"]),
        "normalization_hits": len(a["normalization_hits"]),
    }
    a["doc_id"] = req.doc_id
    return a


@app.post("/api/explain")
def explain(req: ExplainRequest) -> dict:
    return engine().explain(req.query, req.doc_ids, req.model, req.k1, req.b)


# --- evaluasi ------------------------------------------------------------------------
@app.get("/api/evaluation")
def evaluation() -> dict:
    data = engine().evaluation()
    if data is None:
        raise SearchError(
            "EVALUATION_NOT_READY",
            "Hasil evaluasi belum ada. Jalankan: python scripts/run_evaluation.py --all",
            status=404,
        )
    return data


@app.get("/api/evaluation/queries")
def evaluation_queries() -> dict:
    e = engine()
    return {
        "queries": e.queries,
        "qrels": {
            qid: [{"doc_id": d, **v} for d, v in sorted(rows.items())]
            for qid, rows in e.qrels.items()
        },
        "verified": all(v["verified"] for rows in e.qrels.values() for v in rows.values())
        if e.qrels
        else False,
    }


@app.post("/api/metrics")
def metrics(req: MetricsRequest) -> dict:
    """Metrik untuk Mode Penilaian — fungsi yang sama dengan skrip evaluasi."""
    ranked = req.ranked_doc_ids
    relevant = {d for d, g in req.judgments.items() if g >= req.min_grade}
    p_at, r_at, formulas = {}, {}, {}
    for k in sorted(set(req.k_values)):
        if not 1 <= k <= 100:
            raise SearchError("VALIDATION", "k harus 1..100", status=422)
        hits = sum(1 for d in ranked[:k] if d in relevant)
        p_at[str(k)] = precision_at_k(ranked, relevant, k)
        r_at[str(k)] = recall_at_k(ranked, relevant, k)
        formulas[f"P@{k}"] = f"{hits}/{k} = {fmt(p_at[str(k)])}"
        formulas[f"R@{k}"] = (
            f"{hits}/{len(relevant)} = {fmt(r_at[str(k)])}" if relevant else "tidak ada relevan"
        )
    top = max(req.k_values) if req.k_values else 10
    return {
        "p_at": p_at,
        "r_at": r_at,
        "ap": average_precision(ranked, relevant),
        "rr": reciprocal_rank(ranked, relevant),
        "ndcg_at_10": ndcg_at_k(ranked, req.judgments, 10),
        "relevant_judged": len(relevant),
        "judged": len(req.judgments),
        "unjudged_in_topk": sum(1 for d in ranked[:top] if d not in req.judgments),
        "formulas": formulas,
        "note": "R@k dihitung terhadap dokumen relevan yang sudah dinilai saja.",
    }
