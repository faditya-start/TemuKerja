"""Tes pipeline lengkap analyze() (PRD §6.1). Dokumen dan query lewat jalur yang sama."""

from ir.preprocess import DEFAULT_OPTIONS, Analysis, PreprocessOptions, analyze, terms
from ir.stemmer import stem
from ir.stopwords import get_stopwords

RAW = (
    "Dibutuhkan Segera!!! Admin Gudang (Fresh Graduate) – Pria/Wanita usia 21"
    + chr(0xFFFD)
    + "30 thn, "
    "min. SMA/SMK, bisa Part-Time. Hub: 0812-3456-7890"
)


def test_analyze_returns_every_stage():
    a = analyze(RAW)
    assert isinstance(a, Analysis)
    assert a.original == RAW
    assert "0812" not in a.cleaned and chr(0xFFFD) not in a.cleaned
    assert a.casefolded == a.casefolded.lower()
    assert "freshgraduate" in a.normalized and "parttime" in a.normalized
    assert "dibutuhkan" in a.tokens
    assert "dibutuhkan" in a.removed_stopwords and "segera" in a.removed_stopwords
    for t in [
        "admin",
        "gudang",
        "freshgraduate",
        "pria",
        "wanita",
        "usia",
        "sma",
        "smk",
        "parttime",
    ]:
        assert t in a.terms
    for noise in ["dibutuhkan", "segera", "bisa", "hub", "kontak", "21", "30", "thn"]:
        assert noise not in a.terms


def test_minimal_never_lost_as_stopword_by_accident():
    # "min" dinormalisasi ke "minimal"; status stopword mengikuti daftar,
    # bukan hilang di tokenisasi
    a = analyze("min. SMA")
    assert "minimal" in a.tokens


def test_stemming_merges_affixed_forms():
    assert terms("melayani pelanggan") == terms("pelayanan pelanggan")
    assert stem("penjualan") == "jual"


def test_stem_exception_keeps_perawat():
    assert stem("perawat") == "perawat"
    assert "perawat" in terms("Dibutuhkan perawat klinik")


def test_stems_mapping_only_lists_changed_tokens():
    a = analyze("pelayanan gudang")
    assert a.stems == {"pelayanan": "layan"}


def test_query_and_document_share_pipeline():
    doc = terms("Staf Administrasi Warehouse")
    query = terms("admin gudang staff")
    assert set(query) <= set(doc) | {"staff"}
    assert set(doc) == {"staff", "admin", "gudang"}


def test_options_can_disable_stages_for_ablation():
    no_stem = PreprocessOptions(stem=False)
    assert "pelayanan" in terms("pelayanan", no_stem)
    no_stop = PreprocessOptions(stopword=False)
    assert "dan" in terms("admin dan kasir", no_stop)
    no_norm = PreprocessOptions(normalize=False)
    assert "part" not in terms("part time", no_norm)  # 'part' stopword Inggris -> hilang
    assert "parttime" in terms("part time", DEFAULT_OPTIONS)


def test_empty_and_symbol_only_input():
    assert terms("") == []
    assert terms("!!! ••• 123") == []


def test_stopwords_include_all_three_lists():
    sw = get_stopwords()
    assert {"yang", "the", "lowongan"} <= sw


def test_analysis_to_dict_is_json_ready():
    d = analyze("Admin gudang").to_dict()
    assert d["terms"] == ["admin", "gudang"]
    assert isinstance(d["normalization_hits"], list)


def test_stem_overrides_fix_sastrawi_overstemming():
    # Sastrawi: mengecek->ecek, pengecekan->kece, perawatan->awat
    assert stem("mengecek") == stem("pengecekan") == stem("dicek") == "cek"
    assert stem("perawatan") == stem("merawat") == "rawat"
    assert stem("keperawatan") == "perawat"
