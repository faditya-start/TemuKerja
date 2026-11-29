"""Validasi silang urutan peringkat dengan library jadi (PRD §6.4, §6.5, §16).

scikit-learn & rank_bm25 HANYA dipakai di sini sebagai pembanding. Rumus IDF mereka
berbeda (sklearn: ln(N/df)+1; rank_bm25: ln((N-df+0.5)/(df+0.5)) dengan lantai epsilon),
jadi yang dibandingkan adalah urutan (irisan Top-10, Spearman), bukan nilai skor.
"""

import numpy as np
import pytest
from rank_bm25 import BM25Okapi
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer

from ir.bm25 import BM25Model
from ir.corpus import build_index, load_corpus
from ir.preprocess import terms
from ir.vsm import VSMModel

# Draf query uji PRD §8.1 (versi final: data/eval/queries.csv di M7).
QUERIES = [
    "admin gudang",
    "barista part time",
    "staff akuntansi pajak",
    "kurir motor",
    "customer service online shop",
    "content creator tiktok",
    "sales lapangan",
    "perawat klinik",
    "guru bahasa inggris",
    "operator produksi pabrik",
    "magang marketing digital",
    "kasir minimarket",
    "rekrutmen hr fresh graduate",
    "admin online shop tanpa gudang",
    "teknisi ac",
]


@pytest.fixture(scope="module")
def setup():
    corpus = load_corpus()
    ids = [d["doc_id"] for d in corpus]
    toks = [terms(d["text"]) for d in corpus]
    index = build_index(corpus)
    return ids, toks, index


def _top(scores: dict[str, float], k: int = 10) -> list[str]:
    return sorted(scores, key=lambda d: (-scores[d], d))[:k]


@pytest.mark.parametrize("query", QUERIES)
def test_vsm_ranking_agrees_with_sklearn(setup, query):
    ids, toks, index = setup
    vec = TfidfVectorizer(analyzer=lambda x: x, smooth_idf=False)
    matrix = vec.fit_transform(toks)
    qt = terms(query)
    ours = VSMModel(index).score(qt)
    sk = (matrix @ vec.transform([qt]).T).toarray().ravel()
    sk_scores = {ids[i]: sk[i] for i in range(len(ids)) if sk[i] > 0}

    top_ours, top_sk = _top(ours), _top(sk_scores)
    overlap = len(set(top_ours) & set(top_sk)) / min(10, len(top_ours))
    union = sorted(set(ours) | set(sk_scores))
    rho = spearmanr([ours.get(d, 0) for d in union], [sk_scores.get(d, 0) for d in union])
    assert overlap >= 0.8
    assert rho.statistic >= 0.9


@pytest.mark.parametrize("query", QUERIES)
def test_bm25_ranking_agrees_with_rank_bm25(setup, query):
    ids, toks, index = setup
    reference = BM25Okapi(toks, k1=1.5, b=0.75)
    qt = terms(query)
    ours = BM25Model(index).score(qt)
    ref = reference.get_scores(qt)
    ref_scores = {ids[i]: ref[i] for i in np.flatnonzero(ref)}

    top_ours, top_ref = _top(ours), _top(ref_scores)
    overlap = len(set(top_ours) & set(top_ref)) / min(10, len(top_ours))
    common = sorted(ours)
    rho = spearmanr([ours[d] for d in common], [ref_scores.get(d, 0) for d in common])
    assert overlap >= 0.9
    assert rho.statistic >= 0.95
