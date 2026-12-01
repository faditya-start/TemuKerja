"""Menjalankan evaluasi lengkap: model, ablasi preprocessing/pembobotan, dan grid BM25 (PRD §8-9).

Penggunaan:
    python -m scripts.run_evaluation --all
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Sequence
from datetime import UTC, datetime

from ir.bm25 import BM25Config, BM25Model
from ir.boolean import BooleanSyntaxError, EmptyQueryError, boolean_search
from ir.config import EVAL_DIR, RESULTS_DIR
from ir.corpus import CORPUS_PATH, DEFAULT_INDEX_PATH, file_sha256, load_corpus
from ir.index import InvertedIndex
from ir.metrics import (
    average_precision,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
    set_metrics,
)
from ir.preprocess import PreprocessOptions, analyze
from ir.ranking import rank_documents
from ir.vsm import VSMConfig, VSMModel

PREPROCESS_CONFIGS: list[tuple[str, str, PreprocessOptions]] = [
    ("P-FULL", "Lengkap (baseline)", PreprocessOptions(True, True, True, True, True)),
    ("P-NOSTEM", "Tanpa stemming", PreprocessOptions(True, True, True, True, False)),
    ("P-NOSTOP", "Tanpa stopword", PreprocessOptions(True, True, True, False, True)),
    ("P-NONORM", "Tanpa normalisasi", PreprocessOptions(True, True, False, True, True)),
    ("P-MIN", "Minimal (bersih + token)", PreprocessOptions(True, True, False, False, False)),
]

WEIGHTING_CONFIGS: list[tuple[str, str, VSMConfig]] = [
    ("W-RAW", "TF raw, IDF log10 (baseline)", VSMConfig(tf="raw", idf="log")),
    ("W-LOG", "TF 1+log10(tf), IDF log10", VSMConfig(tf="log", idf="log")),
    ("W-BIN", "TF biner, IDF log10", VSMConfig(tf="binary", idf="log")),
    ("W-SMOOTH", "TF raw, IDF smooth", VSMConfig(tf="raw", idf="smooth")),
]

BM25_K1_GRID = [0.9, 1.2, 1.5, 2.0]
BM25_B_GRID = [0.3, 0.5, 0.75, 0.9]


def _eval_ranked(ranked: list[str], relevant: set[str], grades: dict[str, int]) -> dict[str, float]:
    return {
        "p5": round(precision_at_k(ranked, relevant, 5), 6),
        "p10": round(precision_at_k(ranked, relevant, 10), 6),
        "r10": round(recall_at_k(ranked, relevant, 10), 6),
        "ap": round(average_precision(ranked, relevant, cutoff=20), 6),
        "rr": round(reciprocal_rank(ranked, relevant, cutoff=20), 6),
        "ndcg10": round(ndcg_at_k(ranked, grades, 10), 6),
    }


def _mean_metrics(rows: list[dict[str, float]]) -> dict[str, float]:
    keys = ["p5", "p10", "r10", "ap", "rr", "ndcg10"]
    n = len(rows) or 1
    means = {k: round(sum(r[k] for r in rows) / n, 6) for k in keys}
    return {
        "p5": means["p5"],
        "p10": means["p10"],
        "r10": means["r10"],
        "map": means["ap"],
        "mrr": means["rr"],
        "ndcg10": means["ndcg10"],
    }


def _build_index_for_options(
    corpus: list[dict[str, str]], opts: PreprocessOptions
) -> InvertedIndex:
    docs = {d["doc_id"]: analyze(d["text"], opts).terms for d in corpus}
    return InvertedIndex.build(docs, meta={"preprocess": opts.key()})


def _rank_vsm_or_bm25(
    model: VSMModel | BM25Model,
    index: InvertedIndex,
    posted_at: dict[str, str],
    query: str,
    opts: PreprocessOptions,
    k: int = 20,
) -> list[str]:
    qterms = analyze(query, opts).terms
    if not qterms:
        return []
    scores = model.score(qterms)
    qset = set(qterms)
    matched = {d: [t for t in qset if d in index.postings.get(t, {})] for d in scores}
    ranked, _ = rank_documents(scores, matched, posted_at, k=k)
    return [r.doc_id for r in ranked]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Jalankan evaluasi IR TemuKerja")
    parser.add_argument("--all", action="store_true", help="Jalankan juga ablasi dan grid BM25")
    args = parser.parse_args(argv)

    corpus = load_corpus(CORPUS_PATH)
    docs = {d["doc_id"]: d for d in corpus}
    posted_at = {d["doc_id"]: d["posted_at"] for d in corpus}
    index = InvertedIndex.load(DEFAULT_INDEX_PATH, expected_corpus_sha256=file_sha256(CORPUS_PATH))

    with (EVAL_DIR / "queries.csv").open(encoding="utf-8", newline="") as f:
        queries = list(csv.DictReader(f))

    qrels: dict[str, dict[str, int]] = {}
    verified_flags: list[bool] = []
    with (EVAL_DIR / "qrels.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            qrels.setdefault(row["query_id"], {})[row["doc_id"]] = int(row["grade"])
            verified_flags.append(row.get("verified", "").lower() == "true")

    is_draft = not all(verified_flags) if verified_flags else True
    warning = (
        "Qrels masih berisi label draf AI (verified = false). "
        "Angka di bawah hanya untuk uji pipeline dan tidak boleh masuk laporan final."
        if is_draft
        else None
    )

    agreement_path = EVAL_DIR / "agreement.json"
    agreement = (
        json.loads(agreement_path.read_text(encoding="utf-8")) if agreement_path.exists() else None
    )

    vsm = VSMModel(index, VSMConfig())
    bm25 = BM25Model(index, BM25Config())
    default_opts = PreprocessOptions()

    per_query: list[dict] = []
    agg: dict[str, list[dict[str, float]]] = {
        "boolean": [],
        "boolean_rerank": [],
        "vsm": [],
        "bm25": [],
    }
    lenient_agg: dict[str, list[dict[str, float]]] = {"vsm": [], "bm25": []}

    for qrow in queries:
        qid = qrow["query_id"]
        query = qrow["query"]
        bquery = qrow["boolean_query"]
        grades = qrels.get(qid, {})
        rel_strict = {d for d, g in grades.items() if g >= 2}
        rel_lenient = {d for d, g in grades.items() if g >= 1}

        try:
            br = boolean_search(bquery, index)
            bool_all = list(br.doc_ids)
        except (BooleanSyntaxError, EmptyQueryError):
            bool_all = []

        # Boolean + rerank BM25
        bm25_scores = bm25.score(analyze(query, default_opts).terms)
        bool_reranked = sorted(bool_all, key=lambda d: (-round(bm25_scores.get(d, 0.0), 6), d))

        vsm_ranked = _rank_vsm_or_bm25(vsm, index, posted_at, query, default_opts, k=20)
        bm25_ranked = _rank_vsm_or_bm25(bm25, index, posted_at, query, default_opts, k=20)

        m_bool = {
            **_eval_ranked(bool_all, rel_strict, grades),
            **set_metrics(bool_all, rel_strict),
            "total_matches": len(bool_all),
        }
        m_bool_r = _eval_ranked(bool_reranked, rel_strict, grades)
        m_vsm = _eval_ranked(vsm_ranked, rel_strict, grades)
        m_bm25 = _eval_ranked(bm25_ranked, rel_strict, grades)

        agg["boolean"].append(m_bool)
        agg["boolean_rerank"].append(m_bool_r)
        agg["vsm"].append(m_vsm)
        agg["bm25"].append(m_bm25)

        lenient_agg["vsm"].append(_eval_ranked(vsm_ranked, rel_lenient, grades))
        lenient_agg["bm25"].append(_eval_ranked(bm25_ranked, rel_lenient, grades))

        def _top10_meta(ids: list[str], g: dict[str, int] = grades) -> list[dict]:
            return [
                {
                    "doc_id": d,
                    "title": docs[d]["title"],
                    "bidang": docs[d]["bidang"],
                    "grade": g.get(d),
                }
                for d in ids[:10]
            ]

        per_query.append(
            {
                "query_id": qid,
                "query": query,
                "boolean_query": bquery,
                "notes": qrow.get("notes", ""),
                "relevant_count": len(rel_strict),
                "metrics": {
                    "boolean": m_bool,
                    "boolean_rerank": m_bool_r,
                    "vsm": m_vsm,
                    "bm25": m_bm25,
                },
                "top10": {
                    "boolean": _top10_meta(bool_all),
                    "vsm": _top10_meta(vsm_ranked),
                    "bm25": _top10_meta(bm25_ranked),
                },
            }
        )

    models_summary = {name: _mean_metrics(rows) for name, rows in agg.items()}
    models_summary["boolean"]["set_precision"] = round(
        sum(r["precision"] for r in agg["boolean"]) / len(agg["boolean"]), 6
    )
    models_summary["boolean"]["set_recall"] = round(
        sum(r["recall"] for r in agg["boolean"]) / len(agg["boolean"]), 6
    )
    models_summary["boolean"]["set_f1"] = round(
        sum(r["f1"] for r in agg["boolean"]) / len(agg["boolean"]), 6
    )

    preprocessing_ablation: list[dict] = []
    weighting_ablation: list[dict] = []
    bm25_grid: list[dict] = []

    if args.all:
        # 1. Ablasi preprocessing
        for code, label, opts in PREPROCESS_CONFIGS:
            idx = index if code == "P-FULL" else _build_index_for_options(corpus, opts)
            m_vsm = VSMModel(idx, VSMConfig())
            m_bm25 = BM25Model(idx, BM25Config())
            vsm_rows, bm25_rows = [], []
            for qrow in queries:
                grades = qrels.get(qrow["query_id"], {})
                rel = {d for d, g in grades.items() if g >= 2}
                vr = _rank_vsm_or_bm25(m_vsm, idx, posted_at, qrow["query"], opts, k=20)
                br = _rank_vsm_or_bm25(m_bm25, idx, posted_at, qrow["query"], opts, k=20)
                vsm_rows.append(_eval_ranked(vr, rel, grades))
                bm25_rows.append(_eval_ranked(br, rel, grades))
            preprocessing_ablation.append(
                {
                    "code": code,
                    "label": label,
                    "vocab_size": len(idx.postings),
                    "avgdl": round(idx.avgdl, 2),
                    "vsm": _mean_metrics(vsm_rows),
                    "bm25": _mean_metrics(bm25_rows),
                }
            )

        # 2. Ablasi pembobotan VSM
        for code, label, cfg in WEIGHTING_CONFIGS:
            m_vsm = VSMModel(index, cfg)
            vsm_rows = []
            for qrow in queries:
                grades = qrels.get(qrow["query_id"], {})
                rel = {d for d, g in grades.items() if g >= 2}
                vr = _rank_vsm_or_bm25(m_vsm, index, posted_at, qrow["query"], default_opts, k=20)
                vsm_rows.append(_eval_ranked(vr, rel, grades))
            weighting_ablation.append({"code": code, "label": label, **_mean_metrics(vsm_rows)})

        # 3. Grid sensitivitas BM25
        for k1 in BM25_K1_GRID:
            for b in BM25_B_GRID:
                m_bm25 = BM25Model(index, BM25Config(k1=k1, b=b))
                bm25_rows = []
                for qrow in queries:
                    grades = qrels.get(qrow["query_id"], {})
                    rel = {d for d, g in grades.items() if g >= 2}
                    br = _rank_vsm_or_bm25(
                        m_bm25, index, posted_at, qrow["query"], default_opts, k=20
                    )
                    bm25_rows.append(_eval_ranked(br, rel, grades))
                mean = _mean_metrics(bm25_rows)
                bm25_grid.append({"k1": k1, "b": b, "map": mean["map"], "p10": mean["p10"]})

    evaluation_payload = {
        "generated_at": datetime.now(UTC).isoformat(),
        "n_queries": len(queries),
        "n_qrels": sum(len(v) for v in qrels.values()),
        "is_draft": is_draft,
        "warning": warning,
        "agreement": agreement,
        "models": models_summary,
        "lenient_sensitivity": {
            "vsm": _mean_metrics(lenient_agg["vsm"]),
            "bm25": _mean_metrics(lenient_agg["bm25"]),
        },
        "per_query": per_query,
        "preprocessing_ablation": preprocessing_ablation,
        "weighting_ablation": weighting_ablation,
        "bm25_grid": bm25_grid,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "evaluation.json").write_text(
        json.dumps(evaluation_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # CSV per_query
    # lineterminator="\n": csv.writer memakai \r\n sendiri walau berkas dibuka dengan newline="\n",
    # sehingga hasilnya CRLF di Windows dan git menandainya berubah padahal isinya sama.
    with (RESULTS_DIR / "per_query.csv").open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["query_id", "query", "model", "p5", "p10", "r10", "ap", "rr", "ndcg10"])
        for pq in per_query:
            for mname in ("boolean", "boolean_rerank", "vsm", "bm25"):
                m = pq["metrics"][mname]
                w.writerow(
                    [
                        pq["query_id"],
                        pq["query"],
                        mname,
                        m["p5"],
                        m["p10"],
                        m["r10"],
                        m["ap"],
                        m["rr"],
                        m["ndcg10"],
                    ]
                )

    # CSV ablation
    with (RESULTS_DIR / "ablation.csv").open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["type", "code", "label", "model", "map", "p10", "ndcg10", "vocab_size", "avgdl"]
        )
        for row in preprocessing_ablation:
            for mname in ("vsm", "bm25"):
                m = row[mname]
                w.writerow(
                    [
                        "preprocess",
                        row["code"],
                        row["label"],
                        mname,
                        m["map"],
                        m["p10"],
                        m["ndcg10"],
                        row["vocab_size"],
                        row["avgdl"],
                    ]
                )
        for row in weighting_ablation:
            w.writerow(
                [
                    "weighting",
                    row["code"],
                    row["label"],
                    "vsm",
                    row["map"],
                    row["p10"],
                    row["ndcg10"],
                    "",
                    "",
                ]
            )

    # CSV bm25_grid
    with (RESULTS_DIR / "bm25_grid.csv").open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["k1", "b", "map", "p10"])
        for row in bm25_grid:
            w.writerow([row["k1"], row["b"], row["map"], row["p10"]])

    # tables.md siap tempel
    status_tag = "DRAF AI" if is_draft else "TERVERIFIKASI"
    md_lines = [
        "# Tabel Hasil Evaluasi TemuKerja",
        "",
        f"> Dihasilkan otomatis oleh `scripts/run_evaluation.py` ({status_tag}).",
        "",
        "## Perbandingan Model (Rata-rata 15 Query)",
        "",
        "| Model | P@5 | P@10 | R@10 | MAP | MRR | nDCG@10 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for mname in ("boolean", "boolean_rerank", "vsm", "bm25"):
        m = models_summary[mname]
        md_lines.append(
            f"| {mname.upper()} | {m['p5']:.4f} | {m['p10']:.4f} | "
            f"{m['r10']:.4f} | {m['map']:.4f} | {m['mrr']:.4f} | {m['ndcg10']:.4f} |"
        )
    (RESULTS_DIR / "tables.md").write_text(
        "\n".join(md_lines) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"Evaluasi selesai ({'DRAF AI' if is_draft else 'VERIFIED'}). Output -> {RESULTS_DIR}")


if __name__ == "__main__":
    main()
