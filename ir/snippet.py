"""Potongan teks hasil pencarian dengan highlight <mark> (PRD §6.7).

Kata asli di teks dicocokkan dengan istilah query setelah preprocessing yang sama
(mis. "Melayani" -> "layan"), termasuk frasa ternormalisasi dua kata
("Customer Service" -> "customerservice"). Seluruh teks di-escape HTML.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable
from functools import lru_cache

from ir.preprocess import terms as analyze_terms
from ir.stemmer import stem
from ir.stopwords import get_stopwords
from ir.text import load_normalization

_WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
DEFAULT_WIDTH = 220
_SIM_TERMS = {"sima", "simb", "simc"}


@lru_cache(maxsize=20_000)
def _terms_of(fragment: str) -> frozenset[str]:
    """Pipeline penuh — dipakai untuk pasangan kata (frasa)."""
    return frozenset(analyze_terms(fragment))


@lru_cache(maxsize=50_000)
def _word_term(word: str) -> str | None:
    """Jalur cepat untuk satu kata: normalisasi kata -> stopword -> stem.

    Setara dengan analyze() untuk satu token alfanumerik, tanpa 25 regex frasa.
    """
    _, words = load_normalization()
    w = words.get(word, word)
    if w in get_stopwords():
        return None
    return stem(w)


@lru_cache(maxsize=1)
def _phrase_outputs() -> frozenset[str]:
    """Istilah yang hanya bisa lahir dari normalisasi frasa (mis. customerservice)."""
    phrases, _ = load_normalization()
    literal = {stem(rep) for _, rep, _ in phrases if "\\" not in rep}
    return frozenset(literal | _SIM_TERMS)  # aturan "sim\1" menghasilkan sima/simb/simc


def _single_terms(word: str) -> frozenset[str]:
    lw = word.lower()
    if lw.isascii() and lw.isalnum():
        t = _word_term(lw)
        return frozenset([t]) if t else frozenset()
    return _terms_of(lw)  # kata non-ASCII: pakai pipeline penuh (lipat aksen, dll.)


def _match_spans(text: str, query_terms: set[str]) -> list[tuple[int, int]]:
    words = list(_WORD_RE.finditer(text))
    spans: list[tuple[int, int]] = []
    check_pairs = bool(query_terms & _phrase_outputs())
    i = 0
    while i < len(words):
        w = words[i]
        if check_pairs and i + 1 < len(words):  # frasa dua kata -> satu istilah
            nxt = words[i + 1]
            pair = text[w.start() : nxt.end()]
            if len(pair) <= 40 and (_terms_of(pair.lower()) & query_terms) - (
                _single_terms(w.group()) | _single_terms(nxt.group())
            ):
                spans.append((w.start(), nxt.end()))
                i += 2
                continue
        if _single_terms(w.group()) & query_terms:
            spans.append((w.start(), w.end()))
        i += 1
    return spans


def make_snippet(text: str, query_terms: Iterable[str], width: int = DEFAULT_WIDTH) -> str:
    """Pilih jendela ±`width` karakter dengan kecocokan terbanyak, escape, beri <mark>."""
    text = " ".join(text.split())
    qset = set(query_terms)
    spans = _match_spans(text, qset) if qset else []

    if len(text) <= width:
        start, end = 0, len(text)
    elif not spans:
        start, end = 0, width
    else:
        best_start, best_count = spans[0][0], 0
        for s, _ in spans:
            window_start = max(0, s - 30)
            count = sum(1 for a, b in spans if a >= window_start and b <= window_start + width)
            if count > best_count:
                best_start, best_count = window_start, count
        start, end = best_start, min(len(text), best_start + width)

    # rapikan ke batas kata
    if start > 0:
        space = text.find(" ", start)
        start = space + 1 if 0 <= space < start + 20 else start
    if end < len(text):
        space = text.rfind(" ", start, end)
        end = space if space > start else end

    out: list[str] = []
    cursor = start
    for a, b in spans:
        if a < start or b > end:
            continue
        out.append(html.escape(text[cursor:a]))
        out.append(f"<mark>{html.escape(text[a:b])}</mark>")
        cursor = b
    out.append(html.escape(text[cursor:end]))
    snippet = "".join(out).strip()
    return ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else "")
