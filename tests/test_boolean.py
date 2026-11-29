"""Tes Boolean Retrieval (PRD §6.3): lexer, shunting-yard, evaluasi himpunan."""

import pytest

from ir.boolean import BooleanSyntaxError, EmptyQueryError, boolean_search, to_postfix
from tests.fixtures import mini_index


@pytest.fixture(scope="module")
def idx():
    return mini_index()


def ids(result):
    return result.doc_ids


@pytest.mark.parametrize(
    "query,expected",
    [
        ("admin AND NOT malam", ["D2"]),
        ("kurir OR staff", ["D2", "D3"]),
        ("admin gudang", ["D1"]),  # AND implisit
        ("kurir OR staff AND admin", ["D2", "D3"]),  # AND lebih kuat dari OR
        ("(kurir OR staff) AND admin", ["D2"]),
        ("NOT admin", ["D3"]),
        ("admin DAN BUKAN malam", ["D2"]),  # alias Indonesia
        ("kurir ATAU staff", ["D2", "D3"]),
        ("admin && !malam", ["D2"]),  # simbol
        ("admin -malam", ["D2"]),  # -istilah = NOT
        ("gudang || kantor", ["D1", "D2", "D3"]),
        ('"admin gudang"', ["D1"]),  # frasa = AND istilahnya
        ("NOT NOT admin", ["D1", "D2"]),
        ("((admin))", ["D1", "D2"]),
        ("admin and not malam", ["D2"]),  # tidak peka huruf besar-kecil
        ("tidakada", []),
        ("admin AND tidakada", []),
    ],
)
def test_boolean_semantics(idx, query, expected):
    assert ids(boolean_search(query, idx)) == expected


def test_results_sorted_by_doc_id_and_total(idx):
    r = boolean_search("gudang OR admin", idx)
    assert r.doc_ids == ["D1", "D2", "D3"]
    assert r.total == 3


def test_postfix_shown_for_explanation(idx):
    r = boolean_search("kurir OR staff AND admin", idx)
    assert r.postfix == ["kurir", "staff", "admin", "AND", "OR"]
    assert to_postfix("NOT a b")[-1] == "AND"


def test_stopword_operand_is_dropped_with_warning(idx):
    r = boolean_search("admin AND yang", idx)
    assert r.doc_ids == ["D1", "D2"]
    assert any("yang" in w for w in r.warnings)


def test_operand_is_preprocessed_like_documents(idx):
    # "Administrasi" -> normalisasi -> "admin"; "Warehouse" -> "gudang"
    assert boolean_search("Administrasi AND Warehouse", idx).doc_ids == ["D1"]


def test_positive_terms_for_highlighting(idx):
    r = boolean_search("(admin OR kurir) AND NOT malam", idx)
    assert r.positive_terms == ["admin", "kurir"]
    assert r.negative_terms == ["malam"]


@pytest.mark.parametrize(
    "query,position",
    [
        ("(admin", 0),
        ("admin)", 5),
        ("admin AND", 6),
        ("AND admin", 0),
        ("admin AND OR gudang", 10),
        ("admin NOT", 6),
        ("()", 1),
        ('"admin gudang', 0),
    ],
)
def test_syntax_errors_report_position(idx, query, position):
    with pytest.raises(BooleanSyntaxError) as e:
        boolean_search(query, idx)
    assert e.value.position == position
    assert e.value.message


@pytest.mark.parametrize("query", ["", "   ", "yang dan itu", "NOT yang"])
def test_empty_after_preprocessing(idx, query):
    with pytest.raises(EmptyQueryError):
        boolean_search(query, idx)
