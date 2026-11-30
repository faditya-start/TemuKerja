"""Korpus mini PRD §7 — dipakai di laporan, unit test, dan tombol "Muat contoh" di UI."""

from __future__ import annotations

from functools import lru_cache

from ir.index import InvertedIndex

MINI_DOCS: dict[str, list[str]] = {
    "D1": ["admin", "gudang", "shift", "malam"],
    "D2": ["staff", "admin", "kantor"],
    "D3": ["kurir", "gudang"],
}
MINI_TITLES = {
    "D1": "Admin gudang shift malam",
    "D2": "Staff admin kantor",
    "D3": "Kurir gudang",
}
MINI_QUERY = ["admin", "gudang"]


@lru_cache(maxsize=1)
def mini_index() -> InvertedIndex:
    return InvertedIndex.build(MINI_DOCS, meta={"corpus": "mini"})
