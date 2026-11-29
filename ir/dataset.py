"""Pembentukan korpus lowongan level pemula dari dataset Glints (PRD §4.4).

Fungsi di sini murni (tanpa I/O) agar bisa diuji; I/O ada di scripts/build_dataset.py.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections.abc import Iterable, Sequence
from pathlib import Path

ENTRY_EXPERIENCE = "0-1 years"
INTERNSHIP = "INTERNSHIP"
CONTACT_TOKEN = "[kontak]"

_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Email tersamar: "nama @ gmail dot com", "nama @ gmail com".
_OBFUSCATED_EMAIL_RE = re.compile(
    r"[\w.+-]+\s*@\s*[a-z0-9-]+(?:\s*(?:\.|dot)\s*|\s+)(?:com|co\.id|co|id|net|org)\b",
    re.IGNORECASE,
)
# Handle media sosial: "@akun_toko".
_HANDLE_RE = re.compile(r"(?<![\w.])@[a-z0-9_.]{3,}", re.IGNORECASE)
# Nomor HP Indonesia: 08xx / 628xx / +62 8xx, boleh dipisah spasi atau tanda hubung.
_PHONE_RE = re.compile(r"(?<!\d)(?:\+62|62|0)[\s-]?8\d{1,3}(?:[\s-]?\d{2,5}){2,4}(?!\d)")
_WS_RE = re.compile(r"\s+")


def clean_salary(value: str | None) -> str:
    """`"None"`, None, dan string kosong dianggap tidak ada gaji."""
    if value is None:
        return ""
    value = value.strip()
    return "" if value in {"", "None", "none", "null"} else value


def word_count(text: str | None) -> int:
    return len(text.split()) if text else 0


def _norm_ws(text: str | None) -> str:
    return _WS_RE.sub(" ", (text or "")).strip().lower()


def dedup_key(title: str, company: str, description: str | None) -> str:
    """Kunci duplikat: judul | perusahaan | sha1(deskripsi ternormalisasi spasi)."""
    desc_hash = hashlib.sha1(_norm_ws(description).encode("utf-8")).hexdigest()[:16]
    return f"{_norm_ws(title)}|{_norm_ws(company)}|{desc_hash}"


def is_entry_level(row: dict) -> bool:
    return row.get("experience_level") == ENTRY_EXPERIENCE or row.get("job_type") == INTERNSHIP


def anonymize(text: str) -> str:
    """Ganti URL, email (termasuk yang tersamar), handle sosmed, dan nomor HP dengan [kontak]."""
    text = _URL_RE.sub(CONTACT_TOKEN, text)
    text = _EMAIL_RE.sub(CONTACT_TOKEN, text)
    text = _OBFUSCATED_EMAIL_RE.sub(CONTACT_TOKEN, text)
    text = _HANDLE_RE.sub(CONTACT_TOKEN, text)
    return _PHONE_RE.sub(CONTACT_TOKEN, text)


def dedupe(rows: Iterable[dict]) -> list[dict]:
    """Buang duplikat (baris pertama disimpan); kategori duplikat digabung ke `categories`.

    Menambahkan field `key` (dedup_key) pada setiap baris yang disimpan.
    """
    kept: dict[str, dict] = {}
    for row in rows:
        key = dedup_key(row["job_title"], row["company_name"], row.get("job_responsibilities"))
        cat = row.get("category_scraped") or ""
        if key in kept:
            cats = kept[key]["categories"]
            if cat and cat not in cats:
                cats.append(cat)
            continue
        new = dict(row)
        new["key"] = key
        new["categories"] = [cat] if cat else []
        kept[key] = new
    return list(kept.values())


def load_bidang_map(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Return (category -> kode bidang, kode bidang -> label)."""
    data = json.loads(path.read_text(encoding="utf-8"))["bidang"]
    cat_map = {cat: code for code, b in data.items() for cat in b["categories"]}
    labels = {code: b["label"] for code, b in data.items()}
    return cat_map, labels


def assign_bidang(categories: Sequence[str], cat_map: dict[str, str]) -> str | None:
    """Bidang = kategori pertama (urutan kemunculan di sumber) yang terpetakan."""
    for cat in categories:
        if cat in cat_map:
            return cat_map[cat]
    return None


def stratified_sample(
    rows: Sequence[dict], per_bidang: int, codes: Sequence[str], seed: int
) -> list[dict]:
    """Sampling berstrata deterministik.

    Setiap bidang diambil `per_bidang` dokumen. Bila sebuah bidang kekurangan, total
    kekurangan dibagi merata (round-robin sesuai urutan `codes`) ke bidang yang masih
    punya sisa. Hasil tidak bergantung pada urutan input (pool diurutkan per `key`).
    """
    rng = random.Random(seed)
    pools: dict[str, list[dict]] = {}
    for code in codes:
        pool = sorted((r for r in rows if r["bidang"] == code), key=lambda r: r["key"])
        rng.shuffle(pool)
        pools[code] = pool

    quota = {code: min(per_bidang, len(pools[code])) for code in codes}
    deficit = per_bidang * len(codes) - sum(quota.values())
    while deficit > 0:
        progressed = False
        for code in codes:
            if deficit == 0:
                break
            if quota[code] < len(pools[code]):
                quota[code] += 1
                deficit -= 1
                progressed = True
        if not progressed:  # semua pool habis
            break

    return [row for code in codes for row in pools[code][: quota[code]]]


def to_corpus(rows: Sequence[dict], bidang_order: Sequence[str]) -> list[dict]:
    """Ubah baris sumber ke skema korpus (PRD §4.3) dan beri doc_id JOB-0001…

    Urutan: menurut `bidang_order`, lalu `key` (stabil).
    """
    order = {code: i for i, code in enumerate(bidang_order)}
    ordered = sorted(rows, key=lambda r: (order[r["bidang"]], r["key"]))
    corpus = []
    for i, r in enumerate(ordered, start=1):
        title = r["job_title"].strip()
        skills = anonymize((r.get("job_requirements") or "").strip())
        description = anonymize((r.get("job_responsibilities") or "").strip())
        corpus.append(
            {
                "doc_id": f"JOB-{i:04d}",
                "title": title,
                "company": r["company_name"].strip(),
                "location": (r.get("location") or "").strip(),
                "job_type": r.get("job_type") or "",
                "experience": r.get("experience_level") or "",
                "education": r.get("education_req") or "",
                "salary": clean_salary(r.get("salary_range")),
                "posted_at": r.get("posted_date") or "",
                "bidang": r["bidang"],
                "category_raw": "; ".join(r.get("categories") or []),
                "skills": skills,
                "description": description,
                "text": f"{title}\n{skills}\n{description}",
            }
        )
    return corpus
