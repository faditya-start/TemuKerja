"""Korpus mini PRD §7 — dipakai di laporan, unit test, dan tombol "Muat contoh" di UI."""

from ir.index import InvertedIndex

MINI_DOCS: dict[str, list[str]] = {
    "D1": ["admin", "gudang", "shift", "malam"],
    "D2": ["staff", "admin", "kantor"],
    "D3": ["kurir", "gudang"],
}
MINI_QUERY = ["admin", "gudang"]

# Nilai acuan dihitung tangan (PRD §7), presisi 6 desimal.
IDF_COMMON = 0.176091  # log10(3/2)
IDF_RARE = 0.477121  # log10(3/1)
QUERY_NORM = 0.249031
COSINE = {"D1": 0.346242, "D3": 0.244830, "D2": 0.178555}
DOC_NORM = {"D1": 0.719240, "D2": 0.697350, "D3": 0.508579}
DOT = {"D1": 0.062016, "D2": 0.031008, "D3": 0.031008}
BM25 = {"D1": 0.817398, "D3": 0.552945, "D2": 0.470004}
BM25_IDF = 0.470004  # ln(1 + 1.5/2.5)


def mini_index() -> InvertedIndex:
    return InvertedIndex.build(MINI_DOCS)
