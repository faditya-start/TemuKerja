"""Validasi VSM & BM25 terhadap perhitungan manual PRD §7 (selisih < 1e-6)."""

import math

import pytest

from ir.bm25 import BM25Config, BM25Model
from ir.vsm import VSMConfig, VSMModel
from tests import fixtures as fx

TOL = 1e-6


@pytest.fixture
def vsm():
    return VSMModel(fx.mini_index())


@pytest.fixture
def bm25():
    return BM25Model(fx.mini_index())


def test_idf_values(vsm):
    assert vsm.idf["admin"] == pytest.approx(fx.IDF_COMMON, abs=TOL)
    assert vsm.idf["gudang"] == pytest.approx(fx.IDF_COMMON, abs=TOL)
    for t in ("shift", "malam", "staff", "kantor", "kurir"):
        assert vsm.idf[t] == pytest.approx(fx.IDF_RARE, abs=TOL)


def test_doc_norms(vsm):
    for d, norm in fx.DOC_NORM.items():
        assert vsm.doc_norm[d] == pytest.approx(norm, abs=TOL)


def test_cosine_scores_match_manual(vsm):
    scores = vsm.score(fx.MINI_QUERY)
    for d, cos in fx.COSINE.items():
        assert scores[d] == pytest.approx(cos, abs=TOL)


def test_explain_reports_every_step(vsm):
    ex = vsm.explain(fx.MINI_QUERY, ["D1", "D2", "D3"])
    assert ex["N"] == 3
    assert ex["norm_q"] == pytest.approx(fx.QUERY_NORM, abs=TOL)
    terms = {t["term"]: t for t in ex["terms"]}
    assert terms["admin"]["df"] == 2
    assert terms["admin"]["w_q"] == pytest.approx(fx.IDF_COMMON, abs=TOL)
    docs = {d["doc_id"]: d for d in ex["docs"]}
    for d in ("D1", "D2", "D3"):
        assert docs[d]["dot"] == pytest.approx(fx.DOT[d], abs=TOL)
        assert docs[d]["norm_d"] == pytest.approx(fx.DOC_NORM[d], abs=TOL)
        assert docs[d]["cosine"] == pytest.approx(fx.COSINE[d], abs=TOL)
    assert docs["D1"]["weights"]["shift"] == pytest.approx(fx.IDF_RARE, abs=TOL)
    assert "=" in docs["D1"]["formula"]


def test_contributions_sum_to_score(vsm):
    scores = vsm.score(fx.MINI_QUERY)
    for d in ("D1", "D2", "D3"):
        contrib = vsm.contributions(fx.MINI_QUERY, d)
        assert sum(contrib.values()) == pytest.approx(scores[d], abs=1e-12)


def test_bm25_scores_match_manual(bm25):
    assert bm25.idf["admin"] == pytest.approx(fx.BM25_IDF, abs=TOL)
    scores = bm25.score(fx.MINI_QUERY)
    for d, s in fx.BM25.items():
        assert scores[d] == pytest.approx(s, abs=TOL)


def test_bm25_explain_and_contributions(bm25):
    ex = bm25.explain(fx.MINI_QUERY, ["D1", "D3"])
    assert ex["k1"] == 1.5 and ex["b"] == 0.75 and ex["avgdl"] == pytest.approx(3.0)
    docs = {d["doc_id"]: d for d in ex["docs"]}
    assert docs["D1"]["score"] == pytest.approx(fx.BM25["D1"], abs=TOL)
    contrib = bm25.contributions(fx.MINI_QUERY, "D3")
    assert sum(contrib.values()) == pytest.approx(fx.BM25["D3"], abs=TOL)
    assert sum(contrib.values()) == pytest.approx(bm25.score(fx.MINI_QUERY)["D3"], abs=1e-12)


def test_bm25_b_zero_ignores_length():
    m = BM25Model(fx.mini_index(), BM25Config(k1=1.5, b=0.0))
    s = m.score(["gudang"])
    assert s["D1"] == pytest.approx(s["D3"], abs=1e-12)


def test_bm25_repeated_query_term_counts_twice(bm25):
    once = bm25.score(["gudang"])["D3"]
    twice = bm25.score(["gudang", "gudang"])["D3"]
    assert twice == pytest.approx(2 * once)


def test_vsm_variants():
    idx = fx.mini_index()
    log = VSMModel(idx, VSMConfig(tf="log"))
    assert log.tf_weight(10, max_tf=10) == pytest.approx(2.0)
    assert log.tf_weight(0, max_tf=10) == 0.0
    binary = VSMModel(idx, VSMConfig(tf="binary"))
    assert binary.tf_weight(5, max_tf=5) == 1.0
    aug = VSMModel(idx, VSMConfig(tf="aug"))
    assert aug.tf_weight(1, max_tf=2) == pytest.approx(0.75)
    smooth = VSMModel(idx, VSMConfig(idf="smooth"))
    assert smooth.idf["admin"] == pytest.approx(math.log10(4 / 3) + 1)
    none = VSMModel(idx, VSMConfig(idf="none"))
    assert none.idf["admin"] == 1.0


def test_out_of_vocabulary_and_empty_queries(vsm, bm25):
    assert vsm.score(["tidakada"]) == {}
    assert vsm.score([]) == {}
    assert bm25.score(["tidakada"]) == {}
    assert vsm.score(["admin", "tidakada"]).keys() == {"D1", "D2"}


def test_term_in_every_document_has_zero_idf():
    from ir.index import InvertedIndex

    idx = InvertedIndex.build({"A": ["toko", "kasir"], "B": ["toko"]})
    m = VSMModel(idx)
    assert m.idf["toko"] == 0.0
    assert m.score(["toko"]) == {}  # semua skor 0 tidak dikembalikan
