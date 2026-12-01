"""Pembaca CSV yang tahan hasil simpanan Excel/Sheets (BOM, titik koma, CRLF, bukan UTF-8).

Berkas pool diedit manual oleh anotator. Excel pada Windows berbahasa Indonesia menyimpan
CSV dengan titik koma; "CSV UTF-8" menambah BOM. Bila dibaca apa adanya, seluruh header
menjadi satu kolom, dan penjaga make_pool mengira berkas berlabel itu kosong lalu
menimpanya.
"""

import pytest

import scripts.finalize_qrels as fq
import scripts.make_pool as mp
from ir.csvio import CsvFormatError, read_rows

HEADER = [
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
ROW = ["JOB-0001", "Admin Gudang", "PT A", "LOG", "excel", "mencatat barang", "2", "", ""]


def excel_id_bytes(rows):
    """Persis seperti Excel Indonesia 'CSV UTF-8': BOM, titik koma, CRLF."""
    lines = [";".join(HEADER)] + [";".join(r) for r in rows]
    return b"\xef\xbb\xbf" + "\r\n".join(lines).encode("utf-8") + b"\r\n"


def test_reads_plain_utf8_comma_csv(tmp_path):
    p = tmp_path / "Q01.csv"
    p.write_text(",".join(HEADER) + "\n" + ",".join(ROW) + "\n", encoding="utf-8")
    rows = read_rows(p)
    assert rows[0]["doc_id"] == "JOB-0001" and rows[0]["label_a"] == "2"


def test_reads_excel_indonesia_output(tmp_path):
    p = tmp_path / "Q01.csv"
    p.write_bytes(excel_id_bytes([ROW]))
    rows = read_rows(p)
    assert list(rows[0]) == HEADER  # tanpa BOM menempel di "doc_id"
    assert rows[0]["doc_id"] == "JOB-0001" and rows[0]["description"] == "mencatat barang"
    assert rows[0]["label_a"] == "2"


def test_keeps_emoji_and_quoted_commas(tmp_path):
    p = tmp_path / "Q01.csv"
    p.write_text(
        ",".join(HEADER) + '\nJOB-0002,"Kasir, toko",PT B,CSR,,"gaji 🎁 menarik, jujur",1,,\n',
        encoding="utf-8",
    )
    r = read_rows(p)[0]
    assert r["title"] == "Kasir, toko" and r["description"] == "gaji 🎁 menarik, jujur"


def test_non_utf8_file_gives_a_clear_error(tmp_path):
    p = tmp_path / "Q01.csv"
    p.write_bytes(",".join(HEADER).encode() + b"\nJOB-0003,Caf\xe9,PT C,ADM,,x,2,,\n")  # cp1252
    with pytest.raises(CsvFormatError) as e:
        read_rows(p)
    assert "UTF-8" in str(e.value) and "Q01.csv" in str(e.value)


def test_finalize_accepts_excel_indonesia_pool(tmp_path, monkeypatch):
    pool = tmp_path / "pool"
    pool.mkdir()
    (pool / "Q01.csv").write_bytes(excel_id_bytes([ROW]))
    monkeypatch.setattr(fq, "POOL_DIR", pool)
    monkeypatch.setattr(fq, "OUT_PATH", tmp_path / "qrels.csv")
    monkeypatch.setattr(fq, "REPORT_PATH", tmp_path / "agreement.json")
    fq.main(["--allow-single", "--annotator-a", "Ani - 111"])
    assert "JOB-0001,2,Ani - 111" in (tmp_path / "qrels.csv").read_text(encoding="utf-8")


def test_finalize_reports_non_utf8_pool_instead_of_crashing(tmp_path, monkeypatch):
    pool = tmp_path / "pool"
    pool.mkdir()
    (pool / "Q01.csv").write_bytes(
        ",".join(HEADER).encode() + b"\nJOB-0003,Caf\xe9,PT C,ADM,,x,2,,\n"
    )
    monkeypatch.setattr(fq, "POOL_DIR", pool)
    monkeypatch.setattr(fq, "OUT_PATH", tmp_path / "qrels.csv")
    with pytest.raises(SystemExit) as e:
        fq.main(["--allow-single"])
    assert "UTF-8" in str(e.value)
    assert not (tmp_path / "qrels.csv").exists()


def test_make_pool_guard_sees_labels_in_excel_indonesia_file(tmp_path):
    (tmp_path / "Q01.csv").write_bytes(excel_id_bytes([ROW]))
    assert [p.name for p in mp.protected_pool_files(tmp_path)] == ["Q01.csv"]


def test_make_pool_guard_protects_files_it_cannot_read(tmp_path):
    """Berkas yang tidak bisa diverifikasi (bukan UTF-8) dianggap berlabel: lebih aman menolak."""
    (tmp_path / "Q01.csv").write_bytes(b"doc_id,label_a\nJOB-0001,\xe9\n")
    assert [p.name for p in mp.protected_pool_files(tmp_path)] == ["Q01.csv"]
