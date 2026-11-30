"""Tes metrik evaluasi (PRD §8.5) — nilai acuan dihitung tangan."""

import math

import pytest

from ir.metrics import (
    average_precision,
    cohen_kappa,
    dcg_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    set_metrics,
)

RANKED = ["d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d9", "d10"]
REL = {"d1", "d3", "d6", "d20"}  # d20 relevan tapi tidak terambil


def test_precision_at_k():
    assert precision_at_k(RANKED, REL, 5) == pytest.approx(2 / 5)
    assert precision_at_k(RANKED, REL, 10) == pytest.approx(3 / 10)


def test_precision_divides_by_k_even_if_fewer_results():
    assert precision_at_k(["d1", "d2"], REL, 5) == pytest.approx(1 / 5)


def test_recall_at_k():
    assert recall_at_k(RANKED, REL, 10) == pytest.approx(3 / 4)
    assert recall_at_k(RANKED, set(), 10) == 0.0


def test_average_precision():
    # relevan di posisi 1, 3, 6: (1/1 + 2/3 + 3/6) / |R|=4
    assert average_precision(RANKED, REL) == pytest.approx((1 + 2 / 3 + 0.5) / 4)
    assert average_precision(RANKED, set()) == 0.0


def test_average_precision_with_cutoff():
    assert average_precision(RANKED, REL, cutoff=5) == pytest.approx((1 + 2 / 3) / 4)


def test_reciprocal_rank():
    assert reciprocal_rank(["x", "d3"], REL) == pytest.approx(0.5)
    assert reciprocal_rank(["x", "y"], REL) == 0.0
    assert reciprocal_rank(["x", "y", "d1"], REL, cutoff=2) == 0.0


def test_dcg_and_ndcg():
    grades = {"a": 2, "b": 0, "c": 1, "z": 2}
    ranked = ["a", "b", "c"]
    dcg = (2**2 - 1) / math.log2(2) + 0 + (2**1 - 1) / math.log2(4)
    assert dcg_at_k(ranked, grades, 10) == pytest.approx(dcg)
    ideal = (3 / math.log2(2)) + (3 / math.log2(3)) + (1 / math.log2(4))
    assert ndcg_at_k(ranked, grades, 10) == pytest.approx(dcg / ideal)
    assert ndcg_at_k(ranked, {}, 10) == 0.0


def test_set_metrics_for_boolean():
    m = set_metrics({"d1", "d2", "d3", "d4"}, {"d1", "d3", "d9"})
    assert m["precision"] == pytest.approx(0.5)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 * 0.5 * (2 / 3) / (0.5 + 2 / 3))
    assert set_metrics(set(), {"d1"}) == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_cohen_kappa():
    # contoh klasik: 20 item, setuju 15 (10 ya-ya, 5 tidak-tidak)
    a = [1] * 10 + [0] * 5 + [1] * 3 + [0] * 2
    b = [1] * 10 + [0] * 5 + [0] * 3 + [1] * 2
    po = 15 / 20
    pe = (13 / 20) * (12 / 20) + (7 / 20) * (8 / 20)
    assert cohen_kappa(a, b) == pytest.approx((po - pe) / (1 - pe))
    assert cohen_kappa([1, 0, 1], [1, 0, 1]) == pytest.approx(1.0)


def test_weighted_kappa_penalizes_far_disagreement_more():
    near = cohen_kappa([2, 1, 0, 2], [1, 1, 0, 2], weighted=True)
    far = cohen_kappa([2, 1, 0, 2], [0, 1, 0, 2], weighted=True)
    assert near > far
