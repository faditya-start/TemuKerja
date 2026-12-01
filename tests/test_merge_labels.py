"""Tes penggabungan label dari salinan anotator ke berkas pool (M9).

Anotator B tidak boleh melihat label A (kalau tidak, kappa tidak bermakna), jadi B mengisi
salinan kosong. Skrip ini memasukkan kolom B ke pool resmi dengan validasi per doc_id.
"""

import csv

import pytest

import scripts.merge_labels as ml

FIELDS = [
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


def write_pool(path, rows):
    """rows: (doc_id, label_a, label_b, adjudicated)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for doc_id, a, b, adj in rows:
            w.writerow(
                {
                    "doc_id": doc_id,
                    "title": f"Judul, {doc_id}",
                    "company": "PT A",
                    "bidang": "ADM",
                    "skills": "excel",
                    "description": 'kerja "shift" 🎁',
                    "label_a": a,
                    "label_b": b,
                    "adjudicated_grade": adj,
                }
            )


def read_pool(path):
    with path.open(encoding="utf-8", newline="") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(ml, "POOL_DIR", tmp_path / "pool")
    return tmp_path


def test_merges_b_column_without_touching_a_or_other_fields(env):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "2", "", ""), ("JOB-0002", "0", "", "")])
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0002", "", "1", ""), ("JOB-0001", "", "2", "")])  # urutan beda
    ml.main([str(src), "--column", "label_b"])
    rows = read_pool(target)
    assert (rows["JOB-0001"]["label_a"], rows["JOB-0001"]["label_b"]) == ("2", "2")
    assert (rows["JOB-0002"]["label_a"], rows["JOB-0002"]["label_b"]) == ("0", "1")
    assert rows["JOB-0001"]["title"] == "Judul, JOB-0001"  # koma & emoji utuh
    assert rows["JOB-0001"]["description"] == 'kerja "shift" 🎁'
    assert b"\r\n" not in target.read_bytes() and not target.read_bytes().startswith(
        b"\xef\xbb\xbf"
    )


def test_query_is_inferred_from_the_filename_or_given_explicitly(env):
    write_pool(env / "pool" / "Q07.csv", [("JOB-0001", "", "", "")])
    src = env / "label saya - Q07 (Budi).csv"
    write_pool(src, [("JOB-0001", "1", "", "")])
    ml.main([str(src), "--column", "label_a"])
    assert read_pool(env / "pool" / "Q07.csv")["JOB-0001"]["label_a"] == "1"

    anon = env / "salinan.csv"
    write_pool(anon, [("JOB-0001", "", "2", "")])
    with pytest.raises(SystemExit) as e:
        ml.main([str(anon), "--column", "label_b"])
    assert "--query" in str(e.value)
    ml.main([str(anon), "--column", "label_b", "--query", "Q07"])
    assert read_pool(env / "pool" / "Q07.csv")["JOB-0001"]["label_b"] == "2"


def test_unknown_doc_id_aborts_and_leaves_target_untouched(env):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "2", "", "")])
    before = target.read_bytes()
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0001", "", "2", ""), ("JOB-0999", "", "1", "")])  # query salah?
    with pytest.raises(SystemExit) as e:
        ml.main([str(src), "--column", "label_b"])
    assert "JOB-0999" in str(e.value)
    assert target.read_bytes() == before


def test_conflicting_existing_value_blocks_unless_overwrite(env):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "", "1", ""), ("JOB-0002", "", "0", "")])
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0001", "", "2", ""), ("JOB-0002", "", "0", "")])
    with pytest.raises(SystemExit) as e:
        ml.main([str(src), "--column", "label_b"])
    assert "JOB-0001" in str(e.value) and "--overwrite" in str(e.value)
    assert read_pool(target)["JOB-0001"]["label_b"] == "1"
    ml.main([str(src), "--column", "label_b", "--overwrite"])
    assert read_pool(target)["JOB-0001"]["label_b"] == "2"


def test_identical_existing_values_are_fine(env):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "", "2", "")])
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0001", "", "2", "")])
    ml.main([str(src), "--column", "label_b"])
    assert read_pool(target)["JOB-0001"]["label_b"] == "2"


def test_invalid_label_in_source_is_rejected_with_location(env):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "", "", "")])
    before = target.read_bytes()
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0001", "", "ya", "")])
    with pytest.raises(SystemExit) as e:
        ml.main([str(src), "--column", "label_b"])
    assert "JOB-0001" in str(e.value) and "'ya'" in str(e.value)
    assert target.read_bytes() == before


def test_dry_run_reports_without_writing(env, capsys):
    target = env / "pool" / "Q01.csv"
    write_pool(target, [("JOB-0001", "", "", ""), ("JOB-0002", "", "", "")])
    before = target.read_bytes()
    src = env / "Q01_B.csv"
    write_pool(src, [("JOB-0001", "", "2", ""), ("JOB-0002", "", "", "")])
    ml.main([str(src), "--column", "label_b", "--dry-run"])
    assert "1 label" in capsys.readouterr().out
    assert target.read_bytes() == before


def test_accepts_excel_indonesia_source(env):
    write_pool(env / "pool" / "Q01.csv", [("JOB-0001", "", "", "")])
    header = ";".join(FIELDS)
    row = ";".join(["JOB-0001", "Judul", "PT A", "ADM", "excel", "kerja", "", "2", ""])
    src = env / "Q01_B.csv"
    src.write_bytes(b"\xef\xbb\xbf" + f"{header}\r\n{row}\r\n".encode())
    ml.main([str(src), "--column", "label_b"])
    assert read_pool(env / "pool" / "Q01.csv")["JOB-0001"]["label_b"] == "2"


def test_missing_target_pool_gives_clear_error(env):
    src = env / "Q09_B.csv"
    write_pool(src, [("JOB-0001", "", "2", "")])
    with pytest.raises(SystemExit) as e:
        ml.main([str(src), "--column", "label_b"])
    assert "Q09" in str(e.value)
