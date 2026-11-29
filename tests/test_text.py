"""Tes tahap-tahap teks (PRD §6.1): pembersihan, case folding, normalisasi, tokenisasi."""

from ir.text import (
    casefold,
    clean,
    load_normalization,
    normalize_phrases,
    normalize_tokens,
    tokenize,
)

PHRASES, WORDS = load_normalization()

WORD_JOINER = chr(0x2060)
NBSP = chr(0xA0)
REPLACEMENT = chr(0xFFFD)


def test_clean_removes_noise_but_keeps_words():
    raw = (
        f"Dibutuhkan!!!{WORD_JOINER} Admin{NBSP}Gudang • usia 21{REPLACEMENT}30 thn ✨ 🚀 "
        "&amp; Hub: 0812-3456-7890 http://x.co"
    )
    out = clean(raw)
    assert WORD_JOINER not in out and REPLACEMENT not in out and NBSP not in out
    assert "•" not in out and "✨" not in out and "🚀" not in out
    assert "&amp;" not in out and "&" in out
    assert "0812" not in out and "http" not in out
    assert "Dibutuhkan" in out and "Admin Gudang" in out
    assert "21 30" in out
    assert "  " not in out


def test_clean_folds_accents():
    assert clean("Café crème") == "Cafe creme"


def test_casefold():
    assert casefold("Admin GUDANG") == "admin gudang"


def test_phrase_normalization_records_hits():
    text, hits = normalize_phrases(
        "bisa part-time atau paruh waktu, fresh graduate, sim c", PHRASES
    )
    assert text == "bisa parttime atau parttime, freshgraduate, simc"
    assert [h["to"] for h in hits] == ["parttime", "parttime", "freshgraduate", "simc"]
    assert hits[0]["from"] == "part-time"


def test_phrase_normalization_runs_before_english_stopword_split():
    text, _ = normalize_phrases("front office dan full time", PHRASES)
    assert text == "frontoffice dan fulltime"


def test_tokenize_keeps_alnum_drops_pure_numbers_and_symbols():
    tokens = tokenize("min. s1/d3 usia 21-30, sma/smk & c++")
    assert tokens == ["min", "s1", "d3", "usia", "sma", "smk", "c"]


def test_tokenize_case_sensitive_mode():
    assert tokenize("Admin Gudang", lowercase=False) == ["Admin", "Gudang"]


def test_word_normalization():
    tokens, hits = normalize_tokens(["cs", "yg", "warehouse", "admin", "intern"], WORDS)
    assert tokens == ["customerservice", "yang", "gudang", "admin", "magang"]
    assert len(hits) == 4


def test_marketing_digital_word_order_normalized():
    text, _ = normalize_phrases("magang marketing digital", PHRASES)
    assert text == "magang digitalmarketing"
