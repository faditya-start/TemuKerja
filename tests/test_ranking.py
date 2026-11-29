"""Tes ranking, Top-k, tie-breaking (PRD §6.6) dan snippet (PRD §6.7)."""

from ir.ranking import rank_documents
from ir.snippet import make_snippet

POSTED = {
    "A": "2026-06-01T00:00:00Z",
    "B": "2026-06-10T00:00:00Z",
    "C": "2026-06-10T00:00:00Z",
    "D": "2026-05-01T00:00:00Z",
}


def test_sorted_by_score_descending_and_ranked_from_one():
    ranked, total = rank_documents({"A": 0.2, "B": 0.9, "C": 0.5}, {}, POSTED)
    assert [r.doc_id for r in ranked] == ["B", "C", "A"]
    assert [r.rank for r in ranked] == [1, 2, 3]
    assert total == 3
    assert not any(r.tie for r in ranked)


def test_tie_rule_b_more_distinct_matched_terms_first():
    scores = {"A": 0.5, "B": 0.5}
    matched = {"A": ["admin"], "B": ["admin", "gudang"]}
    ranked, _ = rank_documents(scores, matched, POSTED)
    assert [r.doc_id for r in ranked] == ["B", "A"]
    assert ranked[0].tie and ranked[1].tie
    assert ranked[1].tie_break == "b"


def test_tie_rule_c_newer_posting_first():
    ranked, _ = rank_documents({"A": 0.5, "B": 0.5}, {}, POSTED)
    assert [r.doc_id for r in ranked] == ["B", "A"]
    assert ranked[1].tie_break == "c"


def test_tie_rule_d_doc_id_ascending():
    ranked, _ = rank_documents({"C": 0.5, "B": 0.5}, {}, POSTED)
    assert [r.doc_id for r in ranked] == ["B", "C"]
    assert ranked[1].tie_break == "d"


def test_scores_equal_after_rounding_to_six_decimals_are_ties():
    ranked, _ = rank_documents({"A": 0.1234564, "D": 0.1234561}, {}, POSTED)
    assert ranked[0].tie and ranked[1].tie
    assert [r.doc_id for r in ranked] == ["A", "D"]  # A lebih baru (aturan c)


def test_top_k_and_filter_keep_scores_unchanged():
    scores = {"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1}
    ranked, total = rank_documents(scores, {}, POSTED, k=2)
    assert [r.doc_id for r in ranked] == ["A", "B"] and total == 4
    ranked, total = rank_documents(scores, {}, POSTED, k=5, allowed={"B", "D"})
    assert [(r.doc_id, r.score, r.rank) for r in ranked] == [("B", 0.3, 1), ("D", 0.1, 2)]
    assert total == 2


def test_zero_scores_are_not_ranked():
    ranked, total = rank_documents({"A": 0.0, "B": 0.1}, {}, POSTED)
    assert [r.doc_id for r in ranked] == ["B"] and total == 1


def test_snippet_highlights_surface_words_of_stemmed_terms():
    text = "Kami mencari staf untuk Melayani pelanggan dengan ramah di toko."
    snip = make_snippet(text, {"layan", "langgan"})
    assert "<mark>Melayani</mark>" in snip
    assert "<mark>pelanggan</mark>" in snip


def test_snippet_highlights_normalized_phrases():
    snip = make_snippet("Dibutuhkan Customer Service shift pagi", {"customerservice"})
    assert "<mark>Customer Service</mark>" in snip


def test_snippet_escapes_html():
    snip = make_snippet("<script>alert(1)</script> admin gudang", {"admin"})
    assert "<script>" not in snip and "&lt;script&gt;" in snip
    assert "<mark>admin</mark>" in snip


def test_snippet_windows_densest_region_with_ellipsis():
    filler = "lorem " * 80
    text = filler + "admin gudang admin gudang " + filler
    snip = make_snippet(text, {"admin", "gudang"}, width=120)
    assert snip.startswith("…") and snip.endswith("…")
    assert snip.count("<mark>") >= 3
    assert len(snip.replace("<mark>", "").replace("</mark>", "")) <= 125


def test_snippet_without_match_returns_start_of_text():
    snip = make_snippet("Satu dua tiga empat " * 30, {"tidakada"}, width=50)
    assert snip.startswith("Satu dua") and snip.endswith("…")
