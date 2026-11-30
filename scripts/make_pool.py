"""Membentuk pool dokumen per query untuk anotasi relevansi (PRD §8.3).

Menggabungkan Top-20 dari VSM default, BM25 default, varian pembobotan VSM,
dan hasil Boolean (maks 40 acak dengan seed 42), ditambah 5 dokumen acak
dari luar pool sebagai pemeriksaan kebocoran. Urutan diacak dan asal model
disembunyikan agar anotator tidak bias.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

from ir.bm25 import BM25Config, BM25Model
from ir.boolean import BooleanSyntaxError, EmptyQueryError, boolean_search
from ir.config import EVAL_DIR, SEED
from ir.corpus import CORPUS_PATH, DEFAULT_INDEX_PATH, file_sha256, load_corpus
from ir.index import InvertedIndex
from ir.preprocess import analyze
from ir.ranking import rank_documents
from ir.vsm import VSMConfig, VSMModel

POOL_DIR: Path = EVAL_DIR / "pool"


def main() -> None:
    corpus = load_corpus(CORPUS_PATH)
    docs = {d["doc_id"]: d for d in corpus}
    posted_at = {d["doc_id"]: d["posted_at"] for d in corpus}
    index = InvertedIndex.load(DEFAULT_INDEX_PATH, expected_corpus_sha256=file_sha256(CORPUS_PATH))

    vsm_models = [
        VSMModel(index, VSMConfig(tf="raw", idf="log")),
        VSMModel(index, VSMConfig(tf="log", idf="log")),
        VSMModel(index, VSMConfig(tf="binary", idf="log")),
        VSMModel(index, VSMConfig(tf="raw", idf="smooth")),
    ]
    bm25_default = BM25Model(index, BM25Config(k1=1.5, b=0.75))

    with (EVAL_DIR / "queries.csv").open(encoding="utf-8", newline="") as f:
        queries = list(csv.DictReader(f))

    POOL_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    for qrow in queries:
        qid = qrow["query_id"]
        query = qrow["query"]
        bquery = qrow["boolean_query"]
        qterms = analyze(query).terms
        qset = set(qterms)

        pool_ids: set[str] = set()
        for m in [*vsm_models, bm25_default]:
            scores = m.score(qterms)
            matched = {d: [t for t in qset if d in index.postings.get(t, {})] for d in scores}
            ranked, _ = rank_documents(scores, matched, posted_at, k=20)
            pool_ids.update(r.doc_id for r in ranked)

        try:
            br = boolean_search(bquery, index)
            b_ids = list(br.doc_ids)
            if len(b_ids) > 40:
                b_ids = rng.sample(b_ids, 40)
            pool_ids.update(b_ids)
        except (BooleanSyntaxError, EmptyQueryError):
            pass

        outside = [d for d in index.doc_ids if d not in pool_ids]
        leakage = rng.sample(outside, min(5, len(outside)))
        combined = list(pool_ids | set(leakage))
        rng.shuffle(combined)

        out_path = POOL_DIR / f"{qid}.csv"
        with out_path.open("w", encoding="utf-8", newline="\n") as out:
            fieldnames = [
                "doc_id",
                "title",
                "company",
                "bidang",
                "skills",
                "description",
                "label_a",
                "label_b",
                "adjudicated_grade",
            ]
            writer = csv.DictWriter(out, fieldnames=fieldnames)
            writer.writeheader()
            for doc_id in combined:
                doc = docs[doc_id]
                writer.writerow(
                    {
                        "doc_id": doc_id,
                        "title": doc["title"],
                        "company": doc["company"],
                        "bidang": doc["bidang"],
                        "skills": doc["skills"],
                        "description": doc["description"][:400].replace("\n", " "),
                        "label_a": "",
                        "label_b": "",
                        "adjudicated_grade": "",
                    }
                )
        print(f"{qid}: {len(combined)} dokumen -> {out_path.relative_to(EVAL_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
