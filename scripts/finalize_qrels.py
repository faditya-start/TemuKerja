"""Gabungkan anotasi manusia dan buat qrels final untuk M9.

Penggunaan:
  1. Dua anggota mengisi kolom label_a dan label_b pada data/eval/pool/Q*.csv.
  2. Jalankan: python -m scripts.finalize_qrels
  3. Selesaikan baris konflik pada kolom adjudicated_grade (jika ada), lalu jalankan ulang.
"""

from __future__ import annotations

import argparse
import csv
import json

from ir.config import EVAL_DIR
from ir.metrics import cohen_kappa

POOL_DIR = EVAL_DIR / "pool"
OUT_PATH = EVAL_DIR / "qrels.csv"
REPORT_PATH = EVAL_DIR / "agreement.json"


def _grade(value: str) -> int | None:
    value = value.strip()
    if value == "":
        return None
    if value not in {"0", "1", "2"}:
        raise ValueError(f"Label harus 0, 1, atau 2; diterima: {value!r}")
    return int(value)


def main() -> None:
    parser = argparse.ArgumentParser(description="Finalisasi qrels anotasi manusia M9")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Laporkan progres tanpa menulis berkas",
    )
    parser.add_argument(
        "--allow-single",
        action="store_true",
        help="Izinkan satu anotator; Cohen's κ dilaporkan null",
    )
    parser.add_argument(
        "--annotator-a",
        default="annotator_a",
        help="Identitas anotator A yang ditulis ke qrels",
    )
    parser.add_argument(
        "--annotator-b",
        default="",
        help="Identitas anotator B, kosong untuk anotasi tunggal",
    )
    args = parser.parse_args()

    label_a: list[int] = []
    label_b: list[int] = []
    rows: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    incomplete: list[str] = []
    total = 0

    for pool_path in sorted(POOL_DIR.glob("Q*.csv")):
        query_id = pool_path.stem
        with pool_path.open(encoding="utf-8", newline="") as f:
            pool_rows = list(csv.DictReader(f))

        fieldnames = list(pool_rows[0].keys()) if pool_rows else []
        if "label_a" not in fieldnames or "label_b" not in fieldnames:
            raise ValueError(f"{pool_path} tidak memiliki kolom label_a dan label_b")

        for item in pool_rows:
            total += 1
            doc_id = item["doc_id"]
            a = _grade(item.get("label_a", ""))
            b = _grade(item.get("label_b", ""))
            if a is None or (b is None and not args.allow_single):
                incomplete.append(f"{query_id}/{doc_id}: label manusia belum lengkap")
                continue

            label_a.append(a)
            if b is not None:
                label_b.append(b)
            adjudicated = item.get("adjudicated_grade", "").strip()
            resolved = _grade(adjudicated) if adjudicated else None

            if b is not None and a != b and resolved is None:
                conflicts.append(
                    {
                        "query_id": query_id,
                        "doc_id": doc_id,
                        "label_a": str(a),
                        "label_b": str(b),
                    }
                )

            final_grade = resolved if resolved is not None else a
            if b is not None and a != b and resolved is None:
                final_grade = None
            rows.append(
                {
                    "query_id": query_id,
                    "doc_id": doc_id,
                    "grade": "" if final_grade is None else str(final_grade),
                    "annotator_a": args.annotator_a,
                    "annotator_b": args.annotator_b,
                    "verified": "true" if final_grade is not None else "false",
                }
            )

    kappa = (
        cohen_kappa(label_a, label_b, weighted=True)
        if not args.allow_single
        and len(label_a) == len(label_b)
        and label_a
        else None
    )
    agreement = (
        sum(a == b for a, b in zip(label_a, label_b, strict=True)) / len(label_a)
        if not args.allow_single and label_a
        else 0.0
    )
    report = {
        "mode": "single" if args.allow_single else "two_annotators",
        "total_pool": total,
        "annotated": len(label_a),
        "incomplete": len(incomplete),
        "conflicts": len(conflicts),
        "agreement_rate": round(agreement, 6),
        "weighted_kappa": round(kappa, 6) if kappa is not None else None,
        "conflict_rows": conflicts,
        "incomplete_rows": incomplete[:100],
    }

    print(
        f"Pool={total}, anotasi lengkap={len(label_a)}, "
        f"konflik={len(conflicts)}, incomplete={len(incomplete)}"
    )
    if kappa is not None:
        print(f"Agreement={agreement:.4f}, weighted Cohen's κ={kappa:.4f}")

    if args.dry_run:
        return
    if incomplete or conflicts:
        raise SystemExit(
            "M9 belum final: lengkapi label_a/label_b dan "
            "isi adjudicated_grade untuk semua konflik."
        )

    if len(rows) != total:
        raise SystemExit(f"Jumlah qrels ({len(rows)}) tidak sama dengan pool ({total}).")

    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["query_id", "doc_id", "grade", "annotator_a", "annotator_b", "verified"],
        )
        writer.writeheader()
        writer.writerows(rows)

    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Tersimpan: {OUT_PATH}")
    print(f"Tersimpan: {REPORT_PATH}")


if __name__ == "__main__":
    main()
