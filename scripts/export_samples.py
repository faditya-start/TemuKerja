"""Tulis contoh dokumen sebelum vs sesudah preprocessing (E.1.5, PRD §4.4 langkah 9).

    python scripts/export_samples.py

Memilih 5 dokumen dari 5 bidang berbeda secara deterministik (seed 42) dan menyimpan
keluaran setiap tahap analyze() ke data/processed/samples_before_after.json.
"""

from __future__ import annotations

import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ir.config import PROCESSED_DIR, SEED  # noqa: E402
from ir.preprocess import analyze  # noqa: E402

N_SAMPLES = 5


def main() -> None:
    with (PROCESSED_DIR / "corpus.csv").open(encoding="utf-8", newline="") as f:
        corpus = list(csv.DictReader(f))

    rng = random.Random(SEED)
    bidang = sorted({d["bidang"] for d in corpus})
    chosen_bidang = rng.sample(bidang, N_SAMPLES)
    samples = []
    for code in chosen_bidang:
        doc = rng.choice([d for d in corpus if d["bidang"] == code])
        a = analyze(doc["text"]).to_dict()
        samples.append(
            {
                "doc_id": doc["doc_id"],
                "bidang": code,
                "title": doc["title"],
                "stats": {
                    "chars_raw": len(doc["text"]),
                    "tokens": len(a["tokens"]),
                    "removed_stopwords": len(a["removed_stopwords"]),
                    "terms": len(a["terms"]),
                    "unique_terms": len(set(a["terms"])),
                    "normalization_hits": len(a["normalization_hits"]),
                    "stemmed_tokens": len(a["stems"]),
                },
                "analysis": a,
            }
        )

    out = PROCESSED_DIR / "samples_before_after.json"
    out.write_text(
        json.dumps(samples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    for s in samples:
        print(s["doc_id"], s["bidang"], s["title"], s["stats"])
    print(f"-> {out}")


if __name__ == "__main__":
    main()
