# TemuKerja

Mesin pencari lowongan kerja level pemula berbahasa Indonesia. Tiga model temu kembali yang
**ditulis sendiri** dan dibandingkan pada 400 lowongan Glints dari 10 bidang:

- **Boolean Retrieval** (AND, OR, NOT, kurung, frasa),
- **Vector Space Model** (TF-IDF + Cosine Similarity),
- **Okapi BM25**.

Proyek UAS Sistem Temu Kembali Informasi, S1 Informatika, UPN "Veteran" Jakarta (tema 4: Job
Information Retrieval). Spesifikasi lengkap ada di [docs/PRD.md](docs/PRD.md).

> **Panduan lengkap: [docs/PANDUAN.md](docs/PANDUAN.md)** (menjalankan, anotasi M9, deploy Render,
> hari presentasi, dan masalah umum).

## Mulai cepat

Butuh Node.js **20.9+** dan Python **3.12**.

```bash
# 1. Python (pilih salah satu)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements-dev.txt
# atau: python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt

# 2. Frontend dan jalankan
npm ci
npm run dev
```

Windows: ganti `.venv/bin/python` dengan `.venv\Scripts\python.exe`. Aplikasi ada di
<http://localhost:3000>, dokumentasi API di <http://localhost:3000/api/docs>. Venv tidak perlu
diaktifkan: skrip `npm run` memakainya otomatis.

## Memeriksa

```bash
npm run validate
```

Menjalankan ESLint, typecheck, ruff (lint dan format), pytest, dan build produksi, sama dengan CI.

## Halaman

| Rute | Isi |
| :-- | :-- |
| `/` | Beranda dengan demo hasil teratas saat mengetik |
| `/cari` | Pencarian Boolean / VSM / BM25, Top-5/10, filter, "Kenapa peringkat ini?", Mode Penilaian |
| `/bandingkan` | Tiga model berdampingan untuk query yang sama |
| `/lab` | Setiap tahap preprocessing, bisa dimatikan satu per satu |
| `/hitung` | Perhitungan manual TF-IDF, cosine, dan BM25 langkah demi langkah |
| `/evaluasi` | P@5, P@10, R@10, MAP, MRR, nDCG, ablasi, grid BM25 |
| `/dataset` | Asal data, pipeline, dan contoh sebelum/sesudah preprocessing |
| `/lowongan/[id]` | Detail lowongan dan istilah TF-IDF paling khas |
| `/tentang` | Tim, metodologi, pengungkapan AI, referensi |

## Status evaluasi

Label relevansi di `data/eval/qrels.csv` masih **draf AI** (`verified = false`) sampai anotasi
manusia M9 selesai. Angka di halaman Evaluasi belum boleh masuk laporan. Langkahnya ada di
[docs/PANDUAN.md](docs/PANDUAN.md#4-m9-anotasi-manusia-langkah-demi-langkah). Pool anotasi yang
di-commit sudah valid: jangan menjalankan ulang `scripts/make_pool.py`.

## Struktur

```text
app/ components/ lib/    Next.js 16 (App Router), Tailwind v4
api/index.py             FastAPI (/api/*)
ir/                      Mesin IR: preprocess, index, boolean, vsm, bm25, ranking, metrics
scripts/                 Pembentuk data, indeks, pool, evaluasi, finalisasi anotasi
data/                    Korpus, indeks, sumber daya, pool, qrels, hasil evaluasi
tests/                   Tes pytest: IR, API, skrip evaluasi, simulasi alur M9
docs/                    PRD, panduan, keputusan preprocessing, bahan laporan
render.yaml vercel.json  Konfigurasi deploy
```

## Reproduksi dari nol

Korpus, indeks, dan hasil evaluasi sudah ada di repo. Membentuk ulang (hasilnya identik dengan yang
di-commit, sudah diuji pada clone bersih):

```bash
npm run data:build     # unduh Glints dari Hugging Face (±98 MB), bentuk korpus 400 dokumen
npm run index:build    # indeks terbalik
npm run eval           # seluruh evaluasi ke data/results/
```

Sumber data: [alflax77/glints-job-scraping](https://huggingface.co/datasets/alflax77/glints-job-scraping)
(Hugging Face, lisensi MIT, 75.748 baris). Hanya sampel 400 dokumen yang disimpan, dengan kontak
dihapus, untuk keperluan akademik nonkomersial.

## Deploy

**Render** (yang dipakai): `render.yaml` membuat dua layanan gratis (API dan frontend). Langkah,
verifikasi, dan penanganan masalah ada di
[docs/PANDUAN.md](docs/PANDUAN.md#5-deploy-ke-render). **Vercel** juga tersedia lewat
`vercel.json`; di sana `/api/*` dilayani Python Function `api/index.py`.

## Penggunaan AI

Ditulis dengan bantuan AI; pengungkapannya ada di [docs/ai-disclosure.md](docs/ai-disclosure.md).
