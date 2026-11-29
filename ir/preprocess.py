"""Pipeline preprocessing tunggal untuk dokumen DAN query (PRD §6.1).

Urutan: pembersihan -> case folding -> normalisasi frasa -> tokenisasi ->
normalisasi kata -> stopword removal -> stemming.
`analyze()` mengembalikan keluaran setiap tahap (untuk Lab Preprocessing dan API).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from ir.stemmer import stem
from ir.stopwords import get_stopwords
from ir.text import (
    casefold,
    clean,
    load_normalization,
    normalize_phrases,
    normalize_tokens,
    tokenize,
)


@dataclass(frozen=True)
class PreprocessOptions:
    """Saklar per tahap — dipakai untuk ablasi (PRD §9.2) dan toggle di Lab."""

    clean: bool = True
    casefold: bool = True
    normalize: bool = True
    stopword: bool = True
    stem: bool = True

    def key(self) -> str:
        """Kode ringkas, mis. 'C1F1N1S1T1', untuk hash konfigurasi indeks."""
        return "".join(
            f"{k}{int(v)}"
            for k, v in zip(
                "CFNST",
                (self.clean, self.casefold, self.normalize, self.stopword, self.stem),
                strict=True,
            )
        )


DEFAULT_OPTIONS = PreprocessOptions()


@dataclass
class Analysis:
    original: str
    cleaned: str
    casefolded: str
    normalized: str
    tokens: list[str]
    normalization_hits: list[dict] = field(default_factory=list)
    removed_stopwords: list[str] = field(default_factory=list)
    stems: dict[str, str] = field(default_factory=dict)  # hanya token yang berubah
    terms: list[str] = field(default_factory=list)
    options: PreprocessOptions = DEFAULT_OPTIONS

    def to_dict(self) -> dict:
        return asdict(self)


def analyze(text: str, options: PreprocessOptions = DEFAULT_OPTIONS) -> Analysis:
    text = text or ""
    cleaned = clean(text) if options.clean else text
    casefolded = casefold(cleaned) if options.casefold else cleaned

    hits: list[dict] = []
    if options.normalize:
        phrases, words = load_normalization()
        normalized, hits = normalize_phrases(casefolded, phrases)
    else:
        normalized = casefolded

    tokens = tokenize(normalized, lowercase=options.casefold)
    if options.normalize:
        tokens, word_hits = normalize_tokens(tokens, words)
        hits += word_hits

    removed: list[str] = []
    kept = tokens
    if options.stopword:
        sw = get_stopwords()
        kept = []
        for t in tokens:
            (removed if t.lower() in sw else kept).append(t)

    stems: dict[str, str] = {}
    terms = kept
    if options.stem:
        terms = []
        for t in kept:
            s = stem(t)
            if s != t:
                stems[t] = s
            terms.append(s)

    return Analysis(
        original=text,
        cleaned=cleaned,
        casefolded=casefolded,
        normalized=normalized,
        tokens=tokens,
        normalization_hits=hits,
        removed_stopwords=removed,
        stems=stems,
        terms=terms,
        options=options,
    )


def terms(text: str, options: PreprocessOptions = DEFAULT_OPTIONS) -> list[str]:
    """Jalan pintas: hanya daftar istilah akhir (dipakai indeks dan query)."""
    return analyze(text, options).terms
