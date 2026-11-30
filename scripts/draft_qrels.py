"""Membuat draf awal qrels.csv dari pool Q01-Q15 (PRD §8.4).

Semua baris ditandai `annotator_a = "ai_draft"` dan `verified = false`.
Angka dari draf ini TIDAK boleh masuk laporan sebelum diverifikasi manusia (M9).
"""

from __future__ import annotations

import csv
from pathlib import Path

from ir.config import EVAL_DIR
from ir.preprocess import analyze

POOL_DIR: Path = EVAL_DIR / "pool"


def _score_pair(qid: str, query: str, title: str, skills: str, description: str) -> int:
    q_terms = set(analyze(query).terms)
    t_terms = set(analyze(title).terms)
    body_terms = set(analyze(f"{skills} {description}").terms)

    # Kasus khusus Q14: "admin online shop tanpa gudang" -> jika menyebut gudang, bukan 2.
    if qid == "Q14":
        q_terms.discard("tanpa")
        q_terms.discard("gudang")
        if "gudang" in t_terms or "gudang" in body_terms:
            return 0

    if not q_terms:
        return 0

    title_hits = len(q_terms & t_terms)
    all_hits = len(q_terms & (t_terms | body_terms))

    if title_hits == len(q_terms):
        return 2
    if title_hits >= 1 and all_hits == len(q_terms):
        return 2
    if all_hits == len(q_terms) or (title_hits >= 1 and len(q_terms) > 1):
        return 1
    return 0


def main() -> None:
    with (EVAL_DIR / "queries.csv").open(encoding="utf-8", newline="") as f:
        queries = {r["query_id"]: r["query"] for r in csv.DictReader(f)}

    rows: list[dict[str, str]] = []
    counts = {0: 0, 1: 0, 2: 0}

    for qid in sorted(queries):
        pool_path = POOL_DIR / f"{qid}.csv"
        if not pool_path.exists():
            continue
        with pool_path.open(encoding="utf-8", newline="") as f:
            for item in csv.DictReader(f):
                grade = _score_pair(
                    qid,
                    queries[qid],
                    item["title"],
                    item["skills"],
                    item["description"],
                )
                counts[grade] += 1
                rows.append(
                    {
                        "query_id": qid,
                        "doc_id": item["doc_id"],
                        "grade": str(grade),
                        "annotator_a": "ai_draft",
                        "annotator_b": "",
                        "verified": "false",
                    }
                )

    out_path = EVAL_DIR / "qrels.csv"
    with out_path.open("w", encoding="utf-8", newline="\n") as out:
        writer = csv.DictWriter(
            out,
            fieldnames=["query_id", "doc_id", "grade", "annotator_a", "annotator_b", "verified"],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Tersimpan {len(rows)} baris draf AI -> {out_path} (distribusi: {counts})")


if __name__ == "__main__":
    main()
