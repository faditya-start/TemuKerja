"""Tes indeks terbalik (PRD §6.2)."""

import pytest

from ir.index import IndexMismatchError, InvertedIndex
from tests.fixtures import mini_index


def test_postings_df_and_lengths():
    idx = mini_index()
    assert idx.N == 3
    assert idx.doc_ids == ["D1", "D2", "D3"]
    assert idx.postings["admin"] == {"D1": 1, "D2": 1}
    assert idx.postings["gudang"] == {"D1": 1, "D3": 1}
    assert idx.df["admin"] == 2 and idx.df["kurir"] == 1
    assert idx.doc_len == {"D1": 4, "D2": 3, "D3": 2}
    assert idx.avgdl == pytest.approx(3.0)
    assert idx.doc_max_tf["D1"] == 1


def test_term_frequency_counts_repeats():
    idx = InvertedIndex.build({"A": ["kasir", "kasir", "toko"], "B": ["toko"]})
    assert idx.postings["kasir"] == {"A": 2}
    assert idx.doc_max_tf["A"] == 2
    assert idx.vocabulary == ["kasir", "toko"]


def test_save_load_roundtrip(tmp_path):
    idx = InvertedIndex.build(
        {"A": ["kasir"], "B": ["toko", "kasir"]}, meta={"corpus_sha256": "abc"}
    )
    path = tmp_path / "idx.json"
    idx.save(path)
    loaded = InvertedIndex.load(path, expected_corpus_sha256="abc")
    assert loaded.postings == idx.postings
    assert loaded.doc_len == idx.doc_len
    assert loaded.doc_ids == idx.doc_ids
    assert loaded.meta["corpus_sha256"] == "abc"


def test_load_rejects_stale_index(tmp_path):
    path = tmp_path / "idx.json"
    InvertedIndex.build({"A": ["kasir"]}, meta={"corpus_sha256": "old"}).save(path)
    with pytest.raises(IndexMismatchError):
        InvertedIndex.load(path, expected_corpus_sha256="new")


def test_empty_document_is_kept_with_zero_length():
    idx = InvertedIndex.build({"A": ["kasir"], "B": []})
    assert idx.N == 2 and idx.doc_len["B"] == 0
