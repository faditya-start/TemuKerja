"""Metrik evaluasi IR (PRD §8.5). Fungsi yang sama dipakai skrip evaluasi dan /api/metrics.

P@k     = |relevan ∩ top-k| / k
R@k     = |relevan ∩ top-k| / |relevan|
AP      = (1/|R|) · Σ_{k: d_k ∈ R} P@k
RR      = 1 / peringkat dokumen relevan pertama
DCG@k   = Σ_{i=1..k} (2^grade_i − 1) / log2(i + 1);   nDCG@k = DCG@k / IDCG@k
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Collection, Mapping, Sequence


def precision_at_k(ranked: Sequence[str], relevant: Collection[str], k: int) -> float:
    """Dibagi k walau hasil kurang dari k (definisi standar)."""
    return sum(1 for d in ranked[:k] if d in relevant) / k


def recall_at_k(ranked: Sequence[str], relevant: Collection[str], k: int) -> float:
    if not relevant:
        return 0.0
    return sum(1 for d in ranked[:k] if d in relevant) / len(relevant)


def average_precision(
    ranked: Sequence[str], relevant: Collection[str], cutoff: int | None = None
) -> float:
    if not relevant:
        return 0.0
    hits, total = 0, 0.0
    for i, d in enumerate(ranked[:cutoff] if cutoff else ranked, start=1):
        if d in relevant:
            hits += 1
            total += hits / i
    return total / len(relevant)


def reciprocal_rank(
    ranked: Sequence[str], relevant: Collection[str], cutoff: int | None = None
) -> float:
    for i, d in enumerate(ranked[:cutoff] if cutoff else ranked, start=1):
        if d in relevant:
            return 1.0 / i
    return 0.0


def dcg_at_k(ranked: Sequence[str], grades: Mapping[str, int], k: int) -> float:
    return sum(
        (2 ** grades.get(d, 0) - 1) / math.log2(i + 1) for i, d in enumerate(ranked[:k], start=1)
    )


def ndcg_at_k(ranked: Sequence[str], grades: Mapping[str, int], k: int) -> float:
    ideal_order = sorted(grades, key=lambda d: -grades[d])
    ideal = dcg_at_k(ideal_order, grades, k)
    return dcg_at_k(ranked, grades, k) / ideal if ideal > 0 else 0.0


def set_metrics(retrieved: Collection[str], relevant: Collection[str]) -> dict[str, float]:
    """Precision, recall, F1 berbasis himpunan — untuk Boolean (tanpa peringkat)."""
    hit = len(set(retrieved) & set(relevant))
    p = hit / len(retrieved) if retrieved else 0.0
    r = hit / len(relevant) if relevant else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": p, "recall": r, "f1": f1}


def cohen_kappa(a: Sequence[int], b: Sequence[int], weighted: bool = False) -> float:
    """Cohen's κ dua anotator. `weighted=True`: κ berbobot linear untuk label bertingkat."""
    if len(a) != len(b) or not a:
        raise ValueError("Panjang label kedua anotator harus sama dan > 0")
    labels = sorted(set(a) | set(b))
    n = len(a)
    if weighted:
        span = (labels[-1] - labels[0]) or 1

        def w(x: int, y: int) -> float:
            return abs(x - y) / span
    else:

        def w(x: int, y: int) -> float:
            return 0.0 if x == y else 1.0

    observed = sum(w(x, y) for x, y in zip(a, b, strict=True)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[x] * cb[y] * w(x, y) for x in labels for y in labels) / (n * n)
    if expected == 0:
        return 1.0
    return 1.0 - observed / expected
