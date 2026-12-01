"""Gabungkan label dari salinan anotator ke berkas pool resmi (M9).

Untuk query yang dinilai dua orang, anotator B TIDAK boleh melihat label A (kalau tidak,
Cohen's kappa tidak bermakna). Jadi B mengisi salinan pool yang masih kosong, lalu
koordinator memasukkan kolomnya dengan skrip ini. Pencocokan memakai doc_id, bukan nomor
baris, sehingga urutan baris di salinan boleh berbeda.

    python -m scripts.merge_labels "C:\\...\\Q01_B.csv" --column label_b
    python -m scripts.merge_labels salinan.csv --column label_a --query Q07 --dry-run

Skrip berhenti tanpa mengubah apa pun bila ada doc_id yang tidak dikenal (biasanya salah
berkas/query), label di luar 0/1/2, atau label berbeda dengan yang sudah ada (kecuali
`--overwrite`).
"""

from __future__ import annotations

import argparse
import csv
import re
from collections.abc import Sequence
from pathlib import Path

from ir.config import EVAL_DIR
from ir.csvio import CsvFormatError, read_rows

POOL_DIR: Path = EVAL_DIR / "pool"
VALID = {"0", "1", "2"}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Gabungkan kolom label dari salinan anotator")
    parser.add_argument("source", type=Path, help="CSV salinan yang diisi anotator")
    parser.add_argument(
        "--column",
        choices=["label_a", "label_b"],
        required=True,
        help="Kolom yang diambil dari salinan",
    )
    parser.add_argument("--query", help="Mis. Q01; default dibaca dari nama berkas salinan")
    parser.add_argument("--dry-run", action="store_true", help="Laporkan tanpa menulis")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Izinkan mengganti label yang sudah ada dan berbeda",
    )
    args = parser.parse_args(argv)

    query = args.query
    if not query:
        m = re.search(r"Q\d{2}", args.source.name)
        if not m:
            raise SystemExit(
                f"Nomor query tidak terbaca dari nama '{args.source.name}'. Tambahkan --query Q01."
            )
        query = m.group(0)

    target_path = POOL_DIR / f"{query}.csv"
    if not target_path.exists():
        raise SystemExit(f"Pool {query} tidak ditemukan di {POOL_DIR}.")
    try:
        target = read_rows(target_path)
        source = read_rows(args.source)
    except CsvFormatError as e:
        raise SystemExit(str(e)) from e
    if not source or "doc_id" not in source[0] or args.column not in source[0]:
        raise SystemExit(f"{args.source.name} harus memiliki kolom doc_id dan {args.column}.")

    known = {r["doc_id"] for r in target}
    unknown = sorted({r["doc_id"] for r in source} - known)
    if unknown:
        raise SystemExit(
            f"Dibatalkan: {len(unknown)} doc_id di salinan tidak ada di pool {query} "
            f"(mis. {', '.join(unknown[:3])}). Apakah ini berkas query yang benar?"
        )

    incoming: dict[str, str] = {}
    for r in source:
        value = r[args.column].strip()
        if not value:
            continue
        if value not in VALID:
            raise SystemExit(
                f"Dibatalkan: {query}/{r['doc_id']} {args.column}: label harus 0, 1, atau 2; "
                f"diterima: {value!r}"
            )
        incoming[r["doc_id"]] = value

    changed = 0
    conflicts = []
    for row in target:
        value = incoming.get(row["doc_id"])
        if value is None:
            continue
        existing = row[args.column].strip()
        if existing and existing != value:
            conflicts.append(f"{row['doc_id']} ({existing} -> {value})")
            if not args.overwrite:
                continue
        if existing != value:
            row[args.column] = value
            changed += 1
    if conflicts and not args.overwrite:
        raise SystemExit(
            f"Dibatalkan: {len(conflicts)} label berbeda dengan yang sudah ada: "
            f"{', '.join(conflicts[:5])}. Periksa dulu, atau pakai --overwrite."
        )

    print(
        f"{query}: {len(incoming)} label di salinan, {changed} label baru/berubah "
        f"masuk ke kolom {args.column}."
    )
    if args.dry_run:
        return
    with target_path.open("w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=list(target[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(target)
    print(f"Tersimpan: {target_path}")


if __name__ == "__main__":
    main()
