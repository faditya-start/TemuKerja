"""Membuat draf awal qrels.csv dari pool Q01-Q15 (PRD §8.4).

Semua baris ditandai `annotator_a = "ai_draft"` dan `verified = false`.
Angka dari draf ini TIDAK boleh masuk laporan sebelum diverifikasi manusia (M9).

Catatan: label draf dihitung dari kecocokan kata query dengan judul/isi, yaitu sinyal yang
sama dengan yang dipakai VSM dan BM25 untuk mencari. Karena itu draf ini bias ke model
leksikal dan hanya layak untuk menguji pipeline, bukan untuk menilai kualitas model.

Skrip ini menolak menimpa qrels.csv yang sudah berisi label terverifikasi
(`verified = true`) kecuali dengan `--force`.
"""

from __future__ import annotations

import argparse
import csv
from collections.abc import Sequence
from pathlib import Path

from ir.config import EVAL_DIR
from ir.csvio import CsvFormatError, read_rows
from ir.preprocess import analyze

POOL_DIR: Path = EVAL_DIR / "pool"
QUERIES_PATH: Path = EVAL_DIR / "queries.csv"
QRELS_PATH: Path = EVAL_DIR / "qrels.csv"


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


def has_verified_rows(path: Path) -> bool:
    """True bila qrels memuat label terverifikasi, atau tidak bisa dibaca dengan aman."""
    if not path.exists():
        return False
    try:
        return any((r.get("verified") or "").strip().lower() == "true" for r in read_rows(path))
    except CsvFormatError:
        return True


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Buat qrels draf AI (hanya untuk uji pipeline)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Timpa qrels.csv walau sudah berisi label terverifikasi (menghapus hasil M9!)",
    )
    args = parser.parse_args(argv)

    if has_verified_rows(QRELS_PATH) and not args.force:
        raise SystemExit(
            f"Dibatalkan: {QRELS_PATH.name} sudah berisi label terverifikasi (verified = true). "
            "Draf AI akan menimpanya. Gunakan --force hanya jika memang ingin membuangnya."
        )

    with QUERIES_PATH.open(encoding="utf-8", newline="") as f:
        queries = {r["query_id"]: r["query"] for r in csv.DictReader(f)}

    rows: list[dict[str, str]] = []
    counts = {0: 0, 1: 0, 2: 0}

    for qid in sorted(queries):
        pool_path = POOL_DIR / f"{qid}.csv"
        if not pool_path.exists():
            continue
        # read_rows: tahan hasil simpanan Excel (BOM, titik koma) pada berkas pool.
        for item in read_rows(pool_path):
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

    with QRELS_PATH.open("w", encoding="utf-8", newline="\n") as out:
        writer = csv.DictWriter(
            out,
            fieldnames=["query_id", "doc_id", "grade", "annotator_a", "annotator_b", "verified"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Tersimpan {len(rows)} baris draf AI -> {QRELS_PATH} (distribusi: {counts})")


if __name__ == "__main__":
    main()
