"""Tahap teks dasar (PRD §6.1): pembersihan, case folding, normalisasi, tokenisasi."""

from __future__ import annotations

import csv
import html
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from ir.config import RESOURCES_DIR
from ir.dataset import anonymize

# Tanda baca yang dipertahankan agar teks hasil pembersihan tetap terbaca di Lab.
_KEEP_PUNCT = set(".,:;/-'()&%+!?\"")
_REPEAT_PUNCT_RE = re.compile(r"([!?.,:;\-])\1+")
_WS_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_TOKEN_RE_CASED = re.compile(r"[A-Za-z0-9]+")

PhraseRule = tuple[re.Pattern[str], str, str]  # (pola, pengganti, catatan)


def clean(text: str) -> str:
    """Bersihkan teks mentah tanpa mengubah huruf besar/kecil.

    Entitas HTML di-decode; URL, email, handle, dan nomor HP diganti [kontak];
    aksen dilipat (é -> e); karakter format tak terlihat dihapus; bullet, emoji,
    simbol, dan U+FFFD diganti spasi; tanda baca berulang diringkas; spasi dirapikan.
    """
    if not text:
        return ""
    text = anonymize(html.unescape(text))
    out: list[str] = []
    for ch in unicodedata.normalize("NFKD", text):
        cat = unicodedata.category(ch)
        if cat == "Mn" or cat == "Cf":  # tanda diakritik gabungan / karakter format (word joiner)
            continue
        if cat[0] in "LN" or ch.isspace() or ch in _KEEP_PUNCT or ch in "[]":
            out.append(ch)
        else:  # bullet, emoji, simbol, U+FFFD, tanda pisah selain '-'
            out.append(" ")
    text = _REPEAT_PUNCT_RE.sub(r"\1", "".join(out))
    return _WS_RE.sub(" ", text).strip()


def casefold(text: str) -> str:
    return text.lower()


@lru_cache(maxsize=4)
def _load_normalization_cached(path: str) -> tuple[tuple[PhraseRule, ...], dict[str, str]]:
    phrases: list[PhraseRule] = []
    words: dict[str, str] = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["kind"] == "phrase":
                pattern = re.compile(row["pattern"], re.IGNORECASE)
                phrases.append((pattern, row["replacement"], row["note"]))
            elif row["kind"] == "word":
                words[row["pattern"].lower()] = row["replacement"]
    return tuple(phrases), words


def load_normalization(
    path: Path | None = None,
) -> tuple[tuple[PhraseRule, ...], dict[str, str]]:
    """Muat kamus normalisasi: (aturan frasa berurutan, peta kata -> bentuk normal)."""
    return _load_normalization_cached(str(path or RESOURCES_DIR / "normalization.csv"))


def normalize_phrases(text: str, rules: tuple[PhraseRule, ...]) -> tuple[str, list[dict]]:
    """Terapkan aturan frasa berurutan. Return (teks, daftar {rule, from, to})."""
    hits: list[dict] = []
    for pattern, replacement, _note in rules:

        def _sub(m: re.Match[str], _rep: str = replacement, _pat: str = pattern.pattern) -> str:
            to = m.expand(_rep)
            hits.append({"rule": _pat, "from": m.group(0), "to": to})
            return to

        text = pattern.sub(_sub, text)
    return text, hits


def tokenize(text: str, lowercase: bool = True) -> list[str]:
    """Pisah menjadi token alfanumerik; angka murni dibuang (s1, d3 dipertahankan)."""
    regex = _TOKEN_RE if lowercase else _TOKEN_RE_CASED
    return [t for t in regex.findall(text) if not t.isdigit()]


def normalize_tokens(tokens: list[str], words: dict[str, str]) -> tuple[list[str], list[dict]]:
    """Ganti token sesuai peta kata. Return (token, daftar {rule, from, to})."""
    out: list[str] = []
    hits: list[dict] = []
    for t in tokens:
        to = words.get(t.lower())
        if to is not None and to != t:
            hits.append({"rule": f"word:{t.lower()}", "from": t, "to": to})
            out.append(to)
        else:
            out.append(t)
    return out, hits
