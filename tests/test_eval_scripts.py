"""Tes skrip evaluasi & anotasi (PRD §8.3, §8.4, M9).

Fokusnya melindungi kerja anotasi manusia: skrip tidak boleh menimpa label yang sudah diisi,
dan finalisasi harus sesuai PRD (dua anotator pada sebagian query, κ pada irisan tersebut).
"""

import csv
import json
import random

import pytest

import scripts.draft_qrels as dq
import scripts.finalize_qrels as fq
import scripts.make_pool as mp
from ir.config import EVAL_DIR

POOL_FIELDS = [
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
QRELS_FIELDS = ["query_id", "doc_id", "grade", "annotator_a", "annotator_b", "verified"]


def write_pool(path, rows):
    """rows: daftar (doc_id, label_a, label_b, adjudicated)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=POOL_FIELDS)
        w.writeheader()
        for doc_id, a, b, adj in rows:
            w.writerow(
                {
                    "doc_id": doc_id,
                    "title": f"Judul {doc_id}",
                    "company": "PT Contoh",
                    "bidang": "ADM",
                    "skills": "excel",
                    "description": "admin gudang",
                    "label_a": a,
                    "label_b": b,
                    "adjudicated_grade": adj,
                }
            )


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# --- akhir baris & reproduksibilitas -----------------------------------------------------
def test_every_generated_file_uses_lf_line_endings(tmp_path, monkeypatch):
    """csv.writer memakai \\r\\n sendiri; di Windows itu membuat git menandai berkas berubah
    padahal isinya sama dan mengacaukan hash. Semua keluaran skrip harus LF."""
    import scripts.run_evaluation as ev

    monkeypatch.setattr(ev, "RESULTS_DIR", tmp_path / "results")
    ev.main([])  # tanpa --all: tetap menulis semua berkas hasil
    monkeypatch.setattr(mp, "POOL_DIR", tmp_path / "pool")
    mp.main([])
    monkeypatch.setattr(dq, "QRELS_PATH", tmp_path / "qrels_draft.csv")
    monkeypatch.setattr(dq, "POOL_DIR", tmp_path / "pool")
    dq.main([])

    written = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert len(written) >= 5 + 15 + 1
    crlf = [p.name for p in written if b"\r\n" in p.read_bytes()]
    assert crlf == []


# --- make_pool ---------------------------------------------------------------------------
def test_order_pool_sorts_before_shuffle_so_order_never_depends_on_hashing():
    ids = {"JOB-0003", "JOB-0001", "JOB-0002"}
    got = mp.order_pool(ids, ["JOB-0009"], random.Random(7))
    expected = sorted(ids | {"JOB-0009"})
    random.Random(7).shuffle(expected)
    assert got == expected


def test_protected_pool_files_lists_only_files_with_labels(tmp_path):
    write_pool(tmp_path / "Q01.csv", [("JOB-0001", "2", "", "")])
    write_pool(tmp_path / "Q02.csv", [("JOB-0002", "", "", "")])
    write_pool(tmp_path / "Q03.csv", [("JOB-0003", "", "", "1")])
    assert [p.name for p in mp.protected_pool_files(tmp_path)] == ["Q01.csv", "Q03.csv"]


def test_make_pool_refuses_to_overwrite_labelled_pool(tmp_path, monkeypatch):
    monkeypatch.setattr(mp, "POOL_DIR", tmp_path)
    write_pool(tmp_path / "Q01.csv", [("JOB-0001", "2", "", "")])
    before = (tmp_path / "Q01.csv").read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        mp.main([])
    assert "Q01.csv" in str(e.value) and "--force" in str(e.value)
    assert (tmp_path / "Q01.csv").read_text(encoding="utf-8") == before


def test_make_pool_force_overwrites_labelled_pool(tmp_path, monkeypatch):
    monkeypatch.setattr(mp, "POOL_DIR", tmp_path)
    write_pool(tmp_path / "Q01.csv", [("JOB-0001", "2", "", "")])
    mp.main(["--force"])
    rows = read_csv(tmp_path / "Q01.csv")
    assert len(rows) > 10
    assert all(r["label_a"] == "" and r["label_b"] == "" for r in rows)


def test_make_pool_is_stable_and_matches_committed_pool_membership(tmp_path, monkeypatch):
    """Isi pool yang dihasilkan kode saat ini harus sama dengan pool yang di-commit
    (label disimpan per doc_id, jadi isi pool tidak boleh bergeser diam-diam)."""
    monkeypatch.setattr(mp, "POOL_DIR", tmp_path)
    mp.main([])
    first = {p.name: p.read_text(encoding="utf-8") for p in sorted(tmp_path.glob("Q*.csv"))}
    mp.main([])  # tanpa label -> boleh dibuat ulang, hasil harus identik
    second = {p.name: p.read_text(encoding="utf-8") for p in sorted(tmp_path.glob("Q*.csv"))}
    assert first == second and len(first) == 15
    for name in first:
        committed = {r["doc_id"] for r in read_csv(EVAL_DIR / "pool" / name)}
        generated = {r["doc_id"] for r in read_csv(tmp_path / name)}
        assert committed == generated, f"isi pool {name} berbeda dari yang di-commit"


# --- draft_qrels -------------------------------------------------------------------------
@pytest.fixture
def draft_env(tmp_path, monkeypatch):
    (tmp_path / "queries.csv").write_text(
        "query_id,query,boolean_query,notes\nQ01,admin gudang,admin AND gudang,\n",
        encoding="utf-8",
    )
    write_pool(tmp_path / "pool" / "Q01.csv", [("JOB-0001", "", "", ""), ("JOB-0002", "", "", "")])
    monkeypatch.setattr(dq, "QUERIES_PATH", tmp_path / "queries.csv")
    monkeypatch.setattr(dq, "POOL_DIR", tmp_path / "pool")
    monkeypatch.setattr(dq, "QRELS_PATH", tmp_path / "qrels.csv")
    return tmp_path


def write_qrels(path, verified):
    with path.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=QRELS_FIELDS)
        w.writeheader()
        w.writerow(
            {
                "query_id": "Q01",
                "doc_id": "JOB-0001",
                "grade": "2",
                "annotator_a": "Budi - 123" if verified else "ai_draft",
                "annotator_b": "",
                "verified": "true" if verified else "false",
            }
        )


def test_draft_qrels_refuses_to_overwrite_verified_qrels(draft_env):
    path = draft_env / "qrels.csv"
    write_qrels(path, verified=True)
    before = path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        dq.main([])
    assert "--force" in str(e.value)
    assert path.read_text(encoding="utf-8") == before


def test_draft_qrels_regenerates_existing_draft_without_force(draft_env):
    path = draft_env / "qrels.csv"
    write_qrels(path, verified=False)
    dq.main([])
    rows = read_csv(path)
    assert len(rows) == 2
    assert all(r["annotator_a"] == "ai_draft" and r["verified"] == "false" for r in rows)


def test_draft_qrels_force_overwrites_verified(draft_env):
    path = draft_env / "qrels.csv"
    write_qrels(path, verified=True)
    dq.main(["--force"])
    assert all(r["verified"] == "false" for r in read_csv(path))


# --- finalize_qrels ----------------------------------------------------------------------
@pytest.fixture
def fin_env(tmp_path, monkeypatch):
    monkeypatch.setattr(fq, "POOL_DIR", tmp_path / "pool")
    monkeypatch.setattr(fq, "OUT_PATH", tmp_path / "qrels.csv")
    monkeypatch.setattr(fq, "REPORT_PATH", tmp_path / "agreement.json")
    (tmp_path / "pool").mkdir()
    return tmp_path


def report(env):
    return json.loads((env / "agreement.json").read_text(encoding="utf-8"))


TWO = ["--annotator-a", "Ani - 111", "--annotator-b", "Budi - 222"]


def test_two_annotators_complete_and_agreeing(fin_env):
    labels = [("JOB-0001", "2", "2", ""), ("JOB-0002", "1", "1", ""), ("JOB-0003", "0", "0", "")]
    write_pool(fin_env / "pool" / "Q01.csv", labels)
    fq.main(TWO)
    rows = read_csv(fin_env / "qrels.csv")
    assert [(r["doc_id"], r["grade"], r["verified"]) for r in rows] == [
        ("JOB-0001", "2", "true"),
        ("JOB-0002", "1", "true"),
        ("JOB-0003", "0", "true"),
    ]
    assert rows[0]["annotator_a"] == "Ani - 111" and rows[0]["annotator_b"] == "Budi - 222"
    r = report(fin_env)
    assert r["mode"] == "two_annotators"
    assert r["agreement_rate"] == 1.0 and r["weighted_kappa"] == pytest.approx(1.0)


def test_conflict_without_adjudication_blocks_and_writes_nothing(fin_env):
    write_pool(
        fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "1", ""), ("JOB-0002", "0", "0", "")]
    )
    with pytest.raises(SystemExit):
        fq.main(TWO)
    assert not (fin_env / "qrels.csv").exists()
    assert not (fin_env / "agreement.json").exists()


def test_adjudicated_grade_resolves_conflict(fin_env):
    write_pool(
        fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "1", "1"), ("JOB-0002", "0", "0", "")]
    )
    fq.main(TWO)
    rows = {r["doc_id"]: r for r in read_csv(fin_env / "qrels.csv")}
    assert rows["JOB-0001"]["grade"] == "1" and rows["JOB-0001"]["verified"] == "true"
    assert report(fin_env)["conflicts"] == 0


def test_dry_run_reports_without_writing_even_if_incomplete(fin_env, capsys):
    write_pool(fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "", ""), ("JOB-0002", "", "", "")])
    fq.main(["--dry-run", *TWO])
    assert "incomplete=2" in capsys.readouterr().out.replace(" ", "")
    assert not (fin_env / "qrels.csv").exists()


def test_missing_second_label_blocks_in_two_annotator_mode(fin_env):
    write_pool(fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "", "")])
    with pytest.raises(SystemExit):
        fq.main(TWO)
    assert not (fin_env / "qrels.csv").exists()


def test_single_annotator_mode_has_no_kappa(fin_env):
    write_pool(fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "", ""), ("JOB-0002", "0", "", "")])
    fq.main(["--allow-single", "--annotator-a", "Ani - 111"])
    r = report(fin_env)
    assert r["mode"] == "single"
    assert r["weighted_kappa"] is None and r["agreement_rate"] is None
    assert r["double_annotated"] == 0
    rows = read_csv(fin_env / "qrels.csv")
    assert all(x["annotator_b"] == "" and x["verified"] == "true" for x in rows)


def test_progress_table_shows_per_query_counts(fin_env, capsys):
    write_pool(
        fin_env / "pool" / "Q01.csv",
        [("JOB-0001", "2", "2", ""), ("JOB-0002", "1", "0", ""), ("JOB-0003", "", "", "")],
    )
    write_pool(fin_env / "pool" / "Q02.csv", [("JOB-0004", "0", "", "")])
    fq.main(["--dry-run", "--allow-single", *TWO])
    out = capsys.readouterr().out
    lines = {ln.split()[0]: ln.split() for ln in out.splitlines() if ln.startswith("Q0")}
    assert lines["Q01"][1:] == ["3", "2", "2", "1"]  # baris, A terisi, B terisi, konflik
    assert lines["Q02"][1:] == ["1", "1", "0", "0"]
    # baris yang harus diadjudikasi ikut dicetak, lengkap dengan label A dan B
    assert "Q01/JOB-0002  A=1  B=0" in out
    assert "JOB-0001" not in out.split("Konflik yang perlu adjudikasi")[1]  # baris setuju tak ikut


def test_per_query_annotator_names_are_recorded_truthfully(fin_env, monkeypatch):
    """Tiga anggota membagi pekerjaan: nama di qrels harus orang yang benar-benar menilai."""
    (fin_env / "annotators.csv").write_text(
        "query_id,annotator_a,annotator_b\nQ01,Ani - 111,Budi - 222\nQ02,Citra - 333,\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(fq, "ANNOTATORS_PATH", fin_env / "annotators.csv")
    write_pool(fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "2", "")])
    write_pool(fin_env / "pool" / "Q02.csv", [("JOB-0002", "1", "", "")])
    write_pool(fin_env / "pool" / "Q03.csv", [("JOB-0003", "0", "", "")])  # tidak dipetakan
    fq.main(["--allow-single", "--annotator-a", "Default - 000"])
    rows = {r["doc_id"]: r for r in read_csv(fin_env / "qrels.csv")}
    assert (rows["JOB-0001"]["annotator_a"], rows["JOB-0001"]["annotator_b"]) == (
        "Ani - 111",
        "Budi - 222",
    )
    assert (rows["JOB-0002"]["annotator_a"], rows["JOB-0002"]["annotator_b"]) == ("Citra - 333", "")
    assert rows["JOB-0003"]["annotator_a"] == "Default - 000"  # query tanpa pemetaan


def test_annotators_file_without_query_id_column_is_rejected(fin_env, monkeypatch):
    (fin_env / "annotators.csv").write_text("nama,peran\nAni,A\n", encoding="utf-8")
    monkeypatch.setattr(fq, "ANNOTATORS_PATH", fin_env / "annotators.csv")
    write_pool(fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "", "")])
    with pytest.raises(SystemExit) as e:
        fq.main(["--allow-single"])
    assert "query_id" in str(e.value)


def test_committed_annotators_example_covers_all_queries_with_valid_names():
    """Contoh alokasi di repo harus mencakup Q01-Q15 dan memberi tepat 5 query dua anotator."""
    from ir.csvio import read_rows

    rows = read_rows(EVAL_DIR / "annotators.example.csv")
    assert [r["query_id"] for r in rows] == [f"Q{i:02d}" for i in range(1, 16)]
    double = [r["query_id"] for r in rows if r["annotator_b"].strip()]
    assert len(double) == 5
    assert all(r["annotator_a"].strip() != r["annotator_b"].strip() for r in rows)


def test_mixed_mode_computes_kappa_only_on_double_annotated_subset(fin_env):
    # Q01 dinilai dua orang (3 setuju, 1 beda yang sudah diadjudikasi); Q02 hanya oleh A.
    write_pool(
        fin_env / "pool" / "Q01.csv",
        [
            ("JOB-0001", "2", "2", ""),
            ("JOB-0002", "1", "1", ""),
            ("JOB-0003", "0", "0", ""),
            ("JOB-0004", "2", "1", "2"),
        ],
    )
    write_pool(fin_env / "pool" / "Q02.csv", [("JOB-0005", "0", "", ""), ("JOB-0006", "1", "", "")])
    fq.main(["--allow-single", *TWO])
    r = report(fin_env)
    assert r["mode"] == "mixed"
    assert r["total_pool"] == 6 and r["double_annotated"] == 4
    assert r["fully_double_annotated_queries"] == ["Q01"]
    assert r["agreement_rate"] == pytest.approx(0.75)
    assert 0 < r["weighted_kappa"] < 1
    rows = {x["doc_id"]: x for x in read_csv(fin_env / "qrels.csv")}
    assert rows["JOB-0001"]["annotator_b"] == "Budi - 222"
    assert rows["JOB-0005"]["annotator_b"] == ""
    assert rows["JOB-0004"]["grade"] == "2"


def test_invalid_grade_is_rejected_and_names_the_offending_cell(fin_env):
    write_pool(
        fin_env / "pool" / "Q01.csv", [("JOB-0001", "2", "2", ""), ("JOB-0007", "ya", "2", "")]
    )
    with pytest.raises(ValueError) as e:
        fq.main(TWO)
    assert "Q01/JOB-0007 label_a" in str(e.value) and "'ya'" in str(e.value)


def test_empty_pool_never_overwrites_existing_qrels(fin_env):
    write_qrels(fin_env / "qrels.csv", verified=True)
    before = (fin_env / "qrels.csv").read_text(encoding="utf-8")
    with pytest.raises(SystemExit):
        fq.main(TWO)
    assert (fin_env / "qrels.csv").read_text(encoding="utf-8") == before


def test_committed_qrels_match_committed_pool():
    """Setiap pasangan di qrels.csv ada di pool dan sebaliknya (tidak ada baris yatim)."""
    pool = {(p.stem, r["doc_id"]) for p in (EVAL_DIR / "pool").glob("Q*.csv") for r in read_csv(p)}
    qrels = {(r["query_id"], r["doc_id"]) for r in read_csv(EVAL_DIR / "qrels.csv")}
    assert pool == qrels
