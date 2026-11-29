"""Bentuk korpus TemuKerja dari dataset Glints (PRD §4.4).

    python scripts/build_dataset.py                 # unduh lewat Hugging Face
    python scripts/build_dataset.py --csv path.csv  # pakai salinan lokal (offline)

Keluaran:
    data/raw/glints_dataset.csv        salinan sumber (diabaikan git)
    data/raw/SOURCE.json               URL, tanggal unduh, SHA-256, jumlah baris
    data/processed/corpus.csv          korpus final (±400 dokumen)
    data/processed/profile.json        profiling dataset sumber (halaman Dataset, Bab III)
    data/processed/build_log.json      jumlah dokumen per tahap pipeline
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import statistics
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ir.config import PROCESSED_DIR, RAW_DIR, RESOURCES_DIR, SEED  # noqa: E402
from ir.dataset import (  # noqa: E402
    assign_bidang,
    clean_salary,
    dedupe,
    is_entry_level,
    load_bidang_map,
    stratified_sample,
    to_corpus,
    word_count,
)

REPO_ID = "alflax77/glints-job-scraping"
FILENAME = "glints_dataset.csv"
SOURCE_URL = f"https://huggingface.co/datasets/{REPO_ID}"
PER_BIDANG = 40
MIN_WORDS = 60
CORPUS_FIELDS = [
    "doc_id",
    "title",
    "company",
    "location",
    "job_type",
    "experience",
    "education",
    "salary",
    "posted_at",
    "bidang",
    "category_raw",
    "skills",
    "description",
    "text",
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_source(local_csv: Path | None) -> tuple[list[dict], Path, str]:
    """Kembalikan (baris, path salinan mentah, metode)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIR / FILENAME
    if local_csv:
        if local_csv.resolve() != raw_path.resolve():
            shutil.copyfile(local_csv, raw_path)
        method = f"local csv ({local_csv.name})"
    else:
        from datasets import load_dataset  # dependensi dev, tidak dibundel ke Vercel
        from huggingface_hub import hf_hub_download

        ds = load_dataset(REPO_ID, split="train")
        # Berkas asli untuk SHA-256 & reproduksibilitas (memakai cache HF yang sama).
        cached = hf_hub_download(REPO_ID, FILENAME, repo_type="dataset")
        shutil.copyfile(cached, raw_path)
        print(f"[load_dataset] {REPO_ID}: {ds.num_rows} baris")
        method = f'datasets.load_dataset("{REPO_ID}")'

    with raw_path.open(encoding="utf-8", errors="replace", newline="") as f:
        rows = list(csv.DictReader(f))
    return rows, raw_path, method


def profile(rows: list[dict], n_unique: int) -> dict:
    def dist(col: str, top: int = 15) -> dict[str, int]:
        return dict(Counter(r.get(col) or "(kosong)" for r in rows).most_common(top))

    desc_words = [word_count(r.get("job_responsibilities")) for r in rows]
    return {
        "rows": len(rows),
        "unique_after_dedup": n_unique,
        "columns": list(rows[0].keys()) if rows else [],
        "empty": {col: sum(1 for r in rows if not (r.get(col) or "").strip()) for col in rows[0]}
        if rows
        else {},
        "salary_none_string": sum(1 for r in rows if (r.get("salary_range") or "") == "None"),
        "n_categories": len({r.get("category_scraped") for r in rows}),
        "top_categories": dist("category_scraped", 20),
        "experience_level": dist("experience_level"),
        "job_type": dist("job_type"),
        "education_req": dist("education_req"),
        "posted_month": dict(
            sorted(Counter((r.get("posted_date") or "")[:7] for r in rows).items(), reverse=True)[
                :12
            ]
        ),
        "description_words": {
            "median": statistics.median(desc_words) if desc_words else 0,
            "mean": round(statistics.fmean(desc_words), 1) if desc_words else 0,
            "max": max(desc_words, default=0),
        },
        "replacement_char_rows": sum(
            1 for r in rows if chr(0xFFFD) in (r.get("job_responsibilities") or "")
        ),
    }


def write_json(path: Path, data: dict) -> None:
    # newline="\n": hasil identik di Windows/Linux sehingga SHA-256 stabil setelah git checkout.
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--csv", type=Path, help="pakai berkas CSV lokal alih-alih mengunduh")
    args = ap.parse_args()

    rows, raw_path, method = fetch_source(args.csv)
    log: dict[str, int] = {"1_source_rows": len(rows)}

    # 3. bersihkan
    cleaned = [
        r
        for r in rows
        if (r.get("job_title") or "").strip()
        and word_count(r.get("job_responsibilities")) >= MIN_WORDS
    ]
    for r in cleaned:
        r["salary_range"] = clean_salary(r.get("salary_range"))
    log["2_after_clean"] = len(cleaned)

    # 4. dedup
    unique = dedupe(cleaned)
    log["3_after_dedup"] = len(unique)

    # 5. level pemula
    entry = [r for r in unique if is_entry_level(r)]
    log["4_entry_level"] = len(entry)

    # 6. petakan bidang
    cat_map, labels = load_bidang_map(RESOURCES_DIR / "bidang_map.json")
    codes = list(labels)
    for r in entry:
        r["bidang"] = assign_bidang(r["categories"], cat_map)
    mapped = [r for r in entry if r["bidang"]]
    log["5_mapped_to_bidang"] = len(mapped)
    available = Counter(r["bidang"] for r in mapped)

    # 7. sampling berstrata  (8. anonimisasi dilakukan di to_corpus)
    sample = stratified_sample(mapped, per_bidang=PER_BIDANG, codes=codes, seed=SEED)
    corpus = to_corpus(sample, bidang_order=codes)
    log["6_corpus"] = len(corpus)

    # 9. simpan
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    corpus_path = PROCESSED_DIR / "corpus.csv"
    with corpus_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CORPUS_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(corpus)

    source_path = RAW_DIR / "SOURCE.json"
    raw_sha = sha256(raw_path)
    previous = json.loads(source_path.read_text(encoding="utf-8")) if source_path.exists() else {}
    if previous.get("sha256") != raw_sha:  # pertahankan catatan unduhan asli bila berkasnya sama
        write_json(
            source_path,
            {
                "dataset": REPO_ID,
                "url": SOURCE_URL,
                "file": FILENAME,
                "license": "MIT (dataset card)",
                "loaded_with": method,
                "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "sha256": raw_sha,
                "rows": len(rows),
            },
        )
    write_json(PROCESSED_DIR / "profile.json", profile(rows, n_unique=len(dedupe(rows))))
    per_bidang = Counter(d["bidang"] for d in corpus)
    write_json(
        PROCESSED_DIR / "build_log.json",
        {
            "seed": SEED,
            "per_bidang_target": PER_BIDANG,
            "min_description_words": MIN_WORDS,
            "steps": log,
            "available_per_bidang": {c: available.get(c, 0) for c in codes},
            "corpus_per_bidang": {c: per_bidang.get(c, 0) for c in codes},
            "bidang_labels": labels,
            "corpus_sha256": sha256(corpus_path),
        },
    )

    print(json.dumps(log, indent=2))
    print("per bidang:", dict(per_bidang))
    print(f"-> {corpus_path.relative_to(corpus_path.parents[2])}")

    # Contoh sebelum/sesudah preprocessing untuk laporan (E.1.5).
    from export_samples import main as export_samples

    export_samples()


if __name__ == "__main__":
    main()
