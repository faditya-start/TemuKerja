"""Pembaca CSV yang tahan hasil simpanan Excel/Google Sheets.

Berkas pool diedit manual oleh anotator. Hasil simpanan Excel pada Windows berbahasa
Indonesia memakai titik koma sebagai pemisah, "CSV UTF-8" menambahkan BOM, dan "CSV"
biasa memakai encoding ANSI. Dibaca apa adanya, header menjadi satu kolom sehingga
pemeriksaan label gagal tanpa pesan yang jelas.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path


class CsvFormatError(ValueError):
    """Berkas CSV tidak bisa dibaca dengan aman (mis. bukan UTF-8)."""


def read_rows(path: Path) -> list[dict[str, str]]:
    """Baca CSV sebagai daftar dict. Menangani BOM, CRLF, dan pemisah koma atau titik koma."""
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise CsvFormatError(
            f"{path.name}: berkas bukan UTF-8 (biasanya karena disimpan sebagai 'CSV' biasa dari "
            "Excel). Simpan ulang sebagai 'CSV UTF-8 (dipisahkan koma)', atau edit lewat Google "
            "Sheets lalu unduh sebagai CSV."
        ) from e
    if not text.strip():
        return []
    header = text.splitlines()[0]
    delimiter = ";" if header.count(";") > header.count(",") else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    return [
        {k.strip(): (v if isinstance(v, str) else "") for k, v in row.items() if k is not None}
        for row in reader
    ]
