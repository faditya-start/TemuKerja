"""Simulasi ujung-ke-ujung M9 pada struktur pool asli (469 baris, 15 berkas).

Label manusia dibuat SINTETIS di folder sementara hanya untuk membuktikan bahwa jalur
pool -> merge_labels -> finalize_qrels -> run_evaluation berfungsi dan beralih dari
"draf AI" ke "terverifikasi". Tidak ada data asli yang diubah, dan label sintetis ini
bukan penilaian relevansi.
"""

import csv
import json
import shutil

import pytest

import scripts.finalize_qrels as fq
import scripts.merge_labels as ml
import scripts.run_evaluation as ev
from ir.config import EVAL_DIR
from ir.csvio import read_rows


def _rows(path):
    return read_rows(path)


def _write(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    eval_dir = tmp_path / "eval"
    shutil.copytree(EVAL_DIR / "pool", eval_dir / "pool")
    shutil.copy(EVAL_DIR / "queries.csv", eval_dir / "queries.csv")
    shutil.copy(EVAL_DIR / "annotators.example.csv", eval_dir / "annotators.csv")
    monkeypatch.setattr(fq, "POOL_DIR", eval_dir / "pool")
    monkeypatch.setattr(fq, "OUT_PATH", eval_dir / "qrels.csv")
    monkeypatch.setattr(fq, "REPORT_PATH", eval_dir / "agreement.json")
    monkeypatch.setattr(fq, "ANNOTATORS_PATH", eval_dir / "annotators.csv")
    monkeypatch.setattr(ml, "POOL_DIR", eval_dir / "pool")
    monkeypatch.setattr(ev, "EVAL_DIR", eval_dir)
    monkeypatch.setattr(ev, "RESULTS_DIR", tmp_path / "results")
    return eval_dir


def _fake_human_labels(eval_dir):
    """A menilai semua baris; B menilai query ganda lewat salinan kosong yang digabung."""
    annotators = {r["query_id"]: r for r in _rows(eval_dir / "annotators.csv")}
    double = [q for q, r in annotators.items() if r["annotator_b"]]
    conflicts = 0
    for i, pool in enumerate(sorted((eval_dir / "pool").glob("Q*.csv"))):
        qid = pool.stem
        rows = _rows(pool)
        for j, r in enumerate(rows):
            r["label_a"] = str((i + j) % 3)  # deterministik, bukan penilaian nyata
        _write(pool, rows)
        if qid in double:
            # salinan B dibuat dari pool KOSONG (tanpa label A) dengan urutan baris dibalik
            copy = [{**r, "label_a": "", "label_b": r["label_a"]} for r in reversed(rows)]
            for k, r in enumerate(copy):
                if k % 5 == 0:  # B tidak setuju pada tiap baris kelima
                    r["label_b"] = str((int(r["label_b"]) + 1) % 3)
            src = eval_dir / f"{qid}_B.csv"
            _write(src, copy)
            ml.main([str(src), "--column", "label_b"])
            merged = _rows(pool)
            for r in merged:  # adjudikasi: kelompok memilih label A pada tiap konflik
                if r["label_a"] != r["label_b"]:
                    r["adjudicated_grade"] = r["label_a"]
                    conflicts += 1
            _write(pool, merged)
    return double, conflicts


def test_full_m9_flow_turns_draft_into_verified_mixed_evaluation(sandbox):
    double, conflicts = _fake_human_labels(sandbox)
    assert len(double) == 5 and conflicts > 0

    fq.main(["--allow-single", "--annotator-a", "cadangan"])
    report = json.loads((sandbox / "agreement.json").read_text(encoding="utf-8"))
    assert report["mode"] == "mixed"
    assert report["total_pool"] == 469 and report["annotated"] == 469
    assert report["incomplete"] == 0 and report["conflicts"] == 0
    assert sorted(report["fully_double_annotated_queries"]) == sorted(double)
    assert 0.3 <= report["double_annotated_share"] <= 0.4  # PRD §8.3: >= 30%
    assert report["weighted_kappa"] is not None and report["agreement_rate"] < 1

    qrels = _rows(sandbox / "qrels.csv")
    assert len(qrels) == 469 and all(r["verified"] == "true" for r in qrels)
    assert all(r["annotator_a"] != "ai_draft" for r in qrels)
    names = {(r["query_id"], r["annotator_a"], r["annotator_b"]) for r in qrels}
    assert ("Q01", "Anggota 1", "Anggota 2") in names  # nama per query dari annotators.csv
    assert ("Q02", "Anggota 2", "") in names

    ev.main([])  # tanpa --all agar cepat
    out = json.loads((sandbox.parent / "results" / "evaluation.json").read_text(encoding="utf-8"))
    assert out["is_draft"] is False and out["warning"] is None
    assert out["agreement"]["mode"] == "mixed"
    assert out["agreement"]["weighted_kappa"] == report["weighted_kappa"]
    assert out["n_qrels"] == 469 and out["n_queries"] == 15
    assert "TERVERIFIKASI" in (sandbox.parent / "results" / "tables.md").read_text(encoding="utf-8")


def test_incomplete_annotation_blocks_finalize_and_keeps_qrels_absent(sandbox):
    # baru satu query diisi: finalisasi harus menolak dan tidak membuat qrels
    pool = sandbox / "pool" / "Q02.csv"
    rows = _rows(pool)
    for r in rows:
        r["label_a"] = "1"
    _write(pool, rows)
    with pytest.raises(SystemExit):
        fq.main(["--allow-single"])
    assert not (sandbox / "qrels.csv").exists()
