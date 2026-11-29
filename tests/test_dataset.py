"""Tes logika pembentukan korpus (PRD §4.4)."""

from ir.dataset import (
    anonymize,
    assign_bidang,
    clean_salary,
    dedup_key,
    dedupe,
    is_entry_level,
    stratified_sample,
    to_corpus,
    word_count,
)


def _row(title="Admin Gudang", company="PT A", desc="tugas " * 70, cat="Storage", **kw):
    base = {
        "job_title": title,
        "company_name": company,
        "location": "Bekasi",
        "job_type": "FULL_TIME",
        "experience_level": "0-1 years",
        "education_req": "HIGH_SCHOOL",
        "salary_range": "None",
        "job_requirements": "Inventory, Excel",
        "job_responsibilities": desc,
        "posted_date": "2026-06-10T08:00:00.000Z",
        "source_platform": "Glints",
        "category_scraped": cat,
    }
    base.update(kw)
    return base


def test_clean_salary_treats_none_string_as_empty():
    assert clean_salary("None") == ""
    assert clean_salary(None) == ""
    assert clean_salary("  ") == ""
    assert clean_salary("Rp4.000.000 - Rp5.000.000") == "Rp4.000.000 - Rp5.000.000"


def test_word_count():
    assert word_count("satu dua  tiga\nempat") == 4
    assert word_count(None) == 0


def test_dedup_key_ignores_case_and_whitespace():
    a = dedup_key("Admin Gudang", "PT A", "Tugas  utama\nmencatat")
    b = dedup_key("admin gudang", "pt a", "Tugas utama mencatat")
    assert a == b
    assert a != dedup_key("Admin Gudang", "PT B", "Tugas utama mencatat")


def test_is_entry_level():
    assert is_entry_level(_row())
    assert is_entry_level(_row(experience_level="1-3 years", job_type="INTERNSHIP"))
    assert not is_entry_level(_row(experience_level="1-3 years"))


def test_anonymize_replaces_contacts():
    text = "Kirim CV ke hrd@contoh.co.id atau WA 0812-3456-7890 / +62 812 3456 7890, lihat https://glints.com/x"
    out = anonymize(text)
    assert "@" not in out
    assert "0812" not in out and "+62" not in out
    assert "http" not in out
    assert out.count("[kontak]") == 4


def test_anonymize_obfuscated_emails_and_handles():
    assert anonymize("kirim ke lowongan.toko @ gmail dot com subjek") == "kirim ke [kontak] subjek"
    assert anonymize("email soocabeauty @ gmail com  Loker") == "email [kontak]  Loker"
    assert anonymize("cek instagram @jamujelita_official ya") == "cek instagram [kontak] ya"


def test_anonymize_keeps_ages_and_salaries():
    text = "Usia 18-25 tahun, gaji Rp 4.500.000, kerja 8 jam"
    assert anonymize(text) == text


def test_dedupe_keeps_first_and_merges_categories():
    rows = [_row(cat="Storage"), _row(cat="Warehouse Clerk"), _row(title="Kasir", cat="Cashier")]
    out = dedupe(rows)
    assert len(out) == 2
    assert out[0]["categories"] == ["Storage", "Warehouse Clerk"]


def test_assign_bidang_uses_first_mapped_category():
    cat_map = {"Storage": "LOG", "Cashier": "CSR"}
    assert assign_bidang(["Cleaner", "Cashier", "Storage"], cat_map) == "CSR"
    assert assign_bidang(["Cleaner"], cat_map) is None


def _pool(code, n):
    return [{"bidang": code, "key": f"{code}-{i:03d}"} for i in range(n)]


def test_stratified_sample_is_deterministic_and_balanced():
    rows = _pool("ADM", 50) + _pool("LOG", 50)
    a = stratified_sample(rows, per_bidang=10, codes=["ADM", "LOG"], seed=42)
    b = stratified_sample(list(reversed(rows)), per_bidang=10, codes=["ADM", "LOG"], seed=42)
    assert [r["key"] for r in a] == [r["key"] for r in b]
    assert sum(r["bidang"] == "ADM" for r in a) == 10
    assert sum(r["bidang"] == "LOG" for r in a) == 10


def test_stratified_sample_fills_shortfall_from_other_bidang():
    rows = _pool("ADM", 3) + _pool("LOG", 50) + _pool("FNB", 50)
    out = stratified_sample(rows, per_bidang=10, codes=["ADM", "LOG", "FNB"], seed=42)
    assert len(out) == 30
    assert sum(r["bidang"] == "ADM" for r in out) == 3
    counts = {c: sum(r["bidang"] == c for r in out) for c in ("LOG", "FNB")}
    assert sorted(counts.values()) == [13, 14]  # 7 kekurangan dibagi merata


def test_to_corpus_assigns_stable_ids_and_text():
    rows = dedupe([_row(cat="Storage"), _row(title="Kasir", cat="Cashier")])
    for r, code in zip(rows, ["LOG", "CSR"], strict=True):
        r["bidang"] = code
    corpus = to_corpus(rows, bidang_order=["CSR", "LOG"])
    assert [d["doc_id"] for d in corpus] == ["JOB-0001", "JOB-0002"]
    assert corpus[0]["bidang"] == "CSR"
    first = corpus[0]
    assert first["title"] == "Kasir"
    assert first["salary"] == ""
    assert first["text"].startswith("Kasir\nInventory, Excel\n")
    assert set(first) >= {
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
    }
