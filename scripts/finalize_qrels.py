"""Gabungkan anotasi manusia dan buat qrels final untuk M9 (PRD §8.3).

Tiga mode, ditentukan otomatis dari isi pool:
  two_annotators  semua baris dinilai A dan B (tanpa --allow-single wajib begini)
  mixed           --allow-single; sebagian baris dinilai A dan B (mis. 5 dari 15 query),
                  sisanya hanya A. Cohen's kappa dihitung pada baris yang dinilai dua orang.
  single          --allow-single; hanya A. Kappa tidak dapat dihitung.

Penggunaan:
  1. Anotator mengisi label_a (dan label_b) pada data/eval/pool/Q*.csv dengan 0, 1, atau 2.
  2. Periksa progres:  python -m scripts.finalize_qrels --dry-run [opsi]
  3. Baris yang A dan B-nya berbeda: isi adjudicated_grade setelah didiskusikan bersama.
  4. Tulis hasil:      python -m scripts.finalize_qrels [opsi]

Nama anotator: tanpa data/eval/annotators.csv, --annotator-a/--annotator-b dipakai untuk
seluruh baris. Bila pekerjaan dibagi per query, salin data/eval/annotators.example.csv
menjadi annotators.csv agar nama di qrels sesuai orang yang benar-benar menilai.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Sequence

from ir.config import EVAL_DIR
from ir.csvio import CsvFormatError, read_rows
from ir.metrics import cohen_kappa

POOL_DIR = EVAL_DIR / "pool"
OUT_PATH = EVAL_DIR / "qrels.csv"
REPORT_PATH = EVAL_DIR / "agreement.json"
ANNOTATORS_PATH = EVAL_DIR / "annotators.csv"
QRELS_FIELDS = ["query_id", "doc_id", "grade", "annotator_a", "annotator_b", "verified"]


def load_annotators(path) -> dict[str, tuple[str, str]]:
    """Peta query_id -> (nama anotator A, nama anotator B) dari annotators.csv (opsional)."""
    if not path.exists():
        return {}
    try:
        rows = read_rows(path)
    except CsvFormatError as e:
        raise SystemExit(f"{e}\nqrels.csv tidak diubah.") from e
    if rows and "query_id" not in rows[0]:
        raise SystemExit(
            f"{path.name} harus memiliki kolom query_id, annotator_a, annotator_b "
            f"(ditemukan: {', '.join(rows[0])}). qrels.csv tidak diubah."
        )
    return {
        r["query_id"].strip(): (r.get("annotator_a", "").strip(), r.get("annotator_b", "").strip())
        for r in rows
        if r["query_id"].strip()
    }


def _grade(value: str, where: str = "") -> int | None:
    value = value.strip()
    if value == "":
        return None
    if value not in {"0", "1", "2"}:
        place = f"{where}: " if where else ""
        raise ValueError(f"{place}label harus 0, 1, atau 2; diterima: {value!r}")
    return int(value)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Finalisasi qrels anotasi manusia M9")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Laporkan progres tanpa menulis berkas",
    )
    parser.add_argument(
        "--allow-single",
        action="store_true",
        help="Izinkan baris yang hanya dinilai anotator A (mode single/mixed)",
    )
    parser.add_argument(
        "--annotator-a",
        default="annotator_a",
        help='Identitas anotator A yang ditulis ke qrels, mis. "Nama - NIM"',
    )
    parser.add_argument(
        "--annotator-b",
        default="annotator_b",
        help="Identitas anotator B (ditulis hanya pada baris yang memang dinilai B)",
    )
    args = parser.parse_args(argv)

    pool_files = sorted(POOL_DIR.glob("Q*.csv"))
    if not pool_files:
        raise SystemExit(f"Tidak ada berkas pool Q*.csv di {POOL_DIR}. qrels.csv tidak diubah.")

    names = load_annotators(ANNOTATORS_PATH)
    pairs_a: list[int] = []  # label pada baris yang dinilai dua orang
    pairs_b: list[int] = []
    n_annotated = 0
    rows: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    incomplete: list[str] = []
    query_all_double: dict[str, bool] = {}
    progress: dict[str, dict[str, int]] = {}
    total = 0

    for pool_path in pool_files:
        query_id = pool_path.stem
        try:
            pool_rows = read_rows(pool_path)
        except CsvFormatError as e:
            raise SystemExit(f"{e}\nqrels.csv tidak diubah.") from e

        fieldnames = list(pool_rows[0].keys()) if pool_rows else []
        if "label_a" not in fieldnames or "label_b" not in fieldnames:
            raise ValueError(f"{pool_path} tidak memiliki kolom label_a dan label_b")

        query_all_double[query_id] = bool(pool_rows)
        stats = progress[query_id] = {"rows": len(pool_rows), "a": 0, "b": 0, "conflicts": 0}
        for item in pool_rows:
            total += 1
            doc_id = item["doc_id"]
            a = _grade(item.get("label_a", ""), f"{query_id}/{doc_id} label_a")
            b = _grade(item.get("label_b", ""), f"{query_id}/{doc_id} label_b")
            stats["a"] += a is not None
            stats["b"] += b is not None
            if a is None or (b is None and not args.allow_single):
                incomplete.append(f"{query_id}/{doc_id}: label manusia belum lengkap")
                query_all_double[query_id] = False
                continue

            n_annotated += 1
            if b is None:
                query_all_double[query_id] = False
            else:
                pairs_a.append(a)
                pairs_b.append(b)

            adjudicated = item.get("adjudicated_grade", "").strip()
            resolved = (
                _grade(adjudicated, f"{query_id}/{doc_id} adjudicated_grade")
                if adjudicated
                else None
            )

            disagree = b is not None and a != b
            if disagree and resolved is None:
                stats["conflicts"] += 1
                conflicts.append(
                    {
                        "query_id": query_id,
                        "doc_id": doc_id,
                        "label_a": str(a),
                        "label_b": str(b),
                    }
                )
            final_grade = resolved if resolved is not None else a
            if disagree and resolved is None:
                final_grade = None
            rows.append(
                {
                    "query_id": query_id,
                    "doc_id": doc_id,
                    "grade": "" if final_grade is None else str(final_grade),
                    "annotator_a": names.get(query_id, ("", ""))[0] or args.annotator_a,
                    "annotator_b": (names.get(query_id, ("", ""))[1] or args.annotator_b)
                    if b is not None
                    else "",
                    "verified": "true" if final_grade is not None else "false",
                }
            )

    n_double = len(pairs_a)
    if not args.allow_single or n_double == n_annotated and n_double > 0:
        mode = "two_annotators"
    elif n_double == 0:
        mode = "single"
    else:
        mode = "mixed"

    kappa = cohen_kappa(pairs_a, pairs_b, weighted=True) if n_double else None
    agreement = (
        sum(x == y for x, y in zip(pairs_a, pairs_b, strict=True)) / n_double if n_double else None
    )
    fully_double = sorted(q for q, ok in query_all_double.items() if ok)
    report = {
        "mode": mode,
        "total_pool": total,
        "annotated": n_annotated,
        "incomplete": len(incomplete),
        "conflicts": len(conflicts),
        "double_annotated": n_double,
        "double_annotated_share": round(n_double / total, 6) if total else 0.0,
        "total_queries": len(query_all_double),
        "fully_double_annotated_queries": fully_double,
        "agreement_rate": round(agreement, 6) if agreement is not None else None,
        "weighted_kappa": round(kappa, 6) if kappa is not None else None,
        "conflict_rows": conflicts,
        "incomplete_rows": incomplete[:100],
    }

    print("Progres per query (A = label_a terisi, B = label_b terisi):")
    print(f"{'Query':<7}{'Baris':>5}{'A':>6}{'B':>6}{'Konflik':>9}")
    for qid, s in progress.items():
        print(f"{qid:<7}{s['rows']:>5}{s['a']:>6}{s['b']:>6}{s['conflicts']:>9}")
    if conflicts:
        print()
        print(f"Konflik yang perlu adjudikasi ({len(conflicts)}): isi kolom adjudicated_grade")
        for c in conflicts[:40]:
            print(f"  {c['query_id']}/{c['doc_id']}  A={c['label_a']}  B={c['label_b']}")
        if len(conflicts) > 40:
            print(f"  ... dan {len(conflicts) - 40} lainnya")
    print()
    print(
        f"Pool={total}, anotasi lengkap={n_annotated}, "
        f"konflik={len(conflicts)}, incomplete={len(incomplete)}"
    )
    print(
        f"Mode={mode}, dinilai dua anotator={n_double} baris, "
        f"query penuh dua anotator={len(fully_double)}/{len(query_all_double)}"
    )
    if kappa is not None and agreement is not None:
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
        writer = csv.DictWriter(f, fieldnames=QRELS_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Tersimpan: {OUT_PATH}")
    print(f"Tersimpan: {REPORT_PATH}")


if __name__ == "__main__":
    main()
