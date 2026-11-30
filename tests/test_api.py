"""Tes semua endpoint API (PRD §11) dengan TestClient pada korpus nyata."""

import pytest
from fastapi.testclient import TestClient

from api.index import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


def _err(res):
    return res.json()["error"]


# --- status & data -------------------------------------------------------------------
def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["index_loaded"] is True
    assert body["docs"] == 400
    assert len(body["corpus_sha256"]) == 64


def test_openapi_under_api_prefix(client):
    paths = client.get("/api/openapi.json").json()["paths"]
    for p in ["/api/search", "/api/explain", "/api/metrics", "/api/compare", "/api/preprocess"]:
        assert p in paths


def test_stats(client):
    s = client.get("/api/stats").json()
    assert s["n_docs"] == 400
    assert len(s["bidang"]) == 10 and all(b["count"] == 40 for b in s["bidang"])
    assert s["pipeline"]["steps"]["6_corpus"] == 400
    assert s["source"]["sha256"].startswith("61ce5273")
    assert len(s["top_df_terms"]) == 20
    assert len(s["samples"]) == 5
    sample = s["samples"][0]
    assert sample["raw_text"] and sample["terms"]
    assert "analysis" not in sample


def test_documents_paginated_and_filtered(client):
    page = client.get("/api/documents?page=2&size=10").json()
    assert page["total"] == 400 and len(page["items"]) == 10
    assert page["items"][0]["doc_id"] == "JOB-0011"
    log = client.get("/api/documents?bidang=LOG&size=100").json()
    assert log["total"] == 40 and {d["bidang"] for d in log["items"]} == {"LOG"}
    assert client.get("/api/documents?size=500").status_code == 422


def test_document_detail_and_404(client):
    d = client.get("/api/documents/JOB-0001").json()
    assert d["doc_id"] == "JOB-0001" and d["description"]
    assert len(d["top_terms"]) == 10
    assert d["top_terms"][0]["weight"] >= d["top_terms"][-1]["weight"]
    res = client.get("/api/documents/JOB-9999")
    assert res.status_code == 404 and _err(res)["code"] == "NOT_FOUND"


# --- pencarian -----------------------------------------------------------------------
@pytest.mark.parametrize("method", ["vsm", "bm25"])
def test_ranked_search(client, method):
    body = client.post(
        "/api/search", json={"query": "admin gudang", "method": method, "k": 5}
    ).json()
    assert body["method"] == method and body["k"] == 5
    assert body["total_matches"] > 5 and len(body["results"]) == 5
    scores = [r["score"] for r in body["results"]]
    assert scores == sorted(scores, reverse=True)
    assert [r["rank"] for r in body["results"]] == [1, 2, 3, 4, 5]
    top = body["results"][0]
    assert top["term_contrib"] and top["matched_terms"]
    assert "<mark>" in top["snippet"]
    assert body["query_analysis"]["terms"] == ["admin", "gudang"]
    assert body["boolean"] is None


def test_vsm_contributions_sum_to_score(client):
    r = client.post("/api/search", json={"query": "kasir minimarket", "k": 5}).json()["results"][0]
    assert sum(c["value"] for c in r["term_contrib"]) == pytest.approx(r["score"])


def test_boolean_search(client):
    body = client.post(
        "/api/search", json={"query": "admin AND gudang", "method": "boolean", "k": 10}
    ).json()
    assert body["boolean"]["postfix"] == ["admin", "gudang", "AND"]
    ids = [r["doc_id"] for r in body["results"]]
    assert ids == sorted(ids)
    assert all(r["score"] is None and r["term_contrib"] is None for r in body["results"])


def test_boolean_syntax_error_has_position(client):
    res = client.post("/api/search", json={"query": "admin AND (gudang", "method": "boolean"})
    assert res.status_code == 400
    err = _err(res)
    assert err["code"] == "BOOLEAN_SYNTAX" and err["position"] == 10


def test_filters_restrict_candidates_without_changing_scores(client):
    base = client.post("/api/search", json={"query": "admin", "k": 20}).json()["results"]
    flt = client.post(
        "/api/search", json={"query": "admin", "k": 20, "filters": {"bidang": ["LOG"]}}
    ).json()["results"]
    assert flt and all(r["bidang"] == "LOG" for r in flt)
    base_scores = {r["doc_id"]: r["score"] for r in base}
    for r in flt:
        if r["doc_id"] in base_scores:
            assert r["score"] == pytest.approx(base_scores[r["doc_id"]])


@pytest.mark.parametrize(
    "payload,status,code",
    [
        ({"query": "   "}, 400, "EMPTY_QUERY"),
        ({"query": "yang dan itu"}, 400, "EMPTY_QUERY"),
        ({"query": "admin", "k": 7}, 422, "VALIDATION"),
        ({"query": "admin", "method": "lsi"}, 422, "VALIDATION"),
        ({"query": "a" * 301}, 422, "VALIDATION"),
        ({}, 422, "VALIDATION"),
    ],
)
def test_search_errors(client, payload, status, code):
    res = client.post("/api/search", json=payload)
    assert res.status_code == status
    assert _err(res)["code"] == code


def test_compare_runs_three_models(client):
    body = client.post(
        "/api/compare", json={"query": "kurir motor", "boolean_query": "kurir AND motor", "k": 10}
    ).json()
    assert set(body["methods"]) == {"boolean", "vsm", "bm25"}
    assert set(body["overlap"]) >= {"all", "vsm_bm25", "only"}
    assert body["kendall_tau_vsm_bm25"] is None or -1 <= body["kendall_tau_vsm_bm25"] <= 1


def test_preprocess_text_and_doc(client):
    body = client.post("/api/preprocess", json={"text": "Melayani pelanggan, part-time"}).json()
    assert body["terms"] == ["layan", "langgan", "parttime"]
    assert body["counts"]["terms"] == 3
    no_stem = client.post(
        "/api/preprocess", json={"text": "Melayani pelanggan", "stem": False}
    ).json()
    assert no_stem["terms"] == ["melayani", "pelanggan"]
    doc = client.post("/api/preprocess", json={"doc_id": "JOB-0001"}).json()
    assert doc["doc_id"] == "JOB-0001" and doc["counts"]["tokens"] > 0
    assert client.post("/api/preprocess", json={}).status_code == 422


def test_explain_matches_search_scores(client):
    res = client.post("/api/search", json={"query": "admin gudang", "k": 5})
    results = res.json()["results"][:3]
    ids = [r["doc_id"] for r in results]
    ex = client.post("/api/explain", json={"query": "admin gudang", "doc_ids": ids}).json()
    by_id = {d["doc_id"]: d for d in ex["docs"]}
    for r in results:
        assert by_id[r["doc_id"]]["cosine"] == pytest.approx(r["score"], abs=1e-9)
        assert by_id[r["doc_id"]]["matches_engine"] is True


def test_explain_bm25_with_custom_params(client):
    ex = client.post(
        "/api/explain",
        json={
            "query": "admin gudang",
            "doc_ids": ["JOB-0275"],
            "model": "bm25",
            "k1": 1.2,
            "b": 0.5,
        },
    ).json()
    assert ex["k1"] == 1.2 and ex["b"] == 0.5
    assert ex["docs"][0]["matches_engine"] is True


@pytest.mark.parametrize(
    "payload,status",
    [
        ({"query": "admin", "doc_ids": []}, 422),
        ({"query": "admin", "doc_ids": ["JOB-0001"] * 6}, 422),
        ({"query": "admin", "doc_ids": ["JOB-9999"]}, 404),
        ({"query": "admin", "doc_ids": ["JOB-0001"], "model": "boolean"}, 422),
    ],
)
def test_explain_errors(client, payload, status):
    assert client.post("/api/explain", json=payload).status_code == status


# --- evaluasi ------------------------------------------------------------------------
def test_metrics_endpoint(client):
    body = client.post(
        "/api/metrics",
        json={
            "ranked_doc_ids": ["a", "b", "c", "d", "e"],
            "judgments": {"a": 1, "b": 0, "c": 1, "d": 0, "e": 1},
            "k_values": [5],
        },
    ).json()
    assert body["p_at"]["5"] == pytest.approx(0.6)
    assert body["formulas"]["P@5"] == "3/5 = 0,600000"
    assert body["rr"] == 1.0
    assert body["ap"] == pytest.approx((1 + 2 / 3 + 3 / 5) / 3)


def test_evaluation_queries_endpoint_shape(client):
    body = client.get("/api/evaluation/queries").json()
    assert set(body) == {"queries", "qrels", "verified"}
