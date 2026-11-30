# TemuKerja

TemuKerja adalah mesin pencarian lowongan kerja level pemula berbahasa Indonesia.
Implementasinya membandingkan Boolean Retrieval, VSM TF-IDF dengan cosine similarity,
dan Okapi BM25.

## Persyaratan

- Windows, macOS, atau Linux
- Python 3.12
- Node.js 20+

## Menjalankan lokal

```bash
# 1. Buat virtual environment Python
py -3.12 -m venv .venv
.venv\Scripts\activate

# 2. Pasang dependensi
pip install -r requirements-dev.txt

# 3. Pasang dependensi frontend
npm ci

# 4. Jalankan Next.js dan FastAPI
npm run dev
```

Aplikasi tersedia di `http://localhost:3000`. API tersedia di `http://localhost:8000/api`.

macOS/Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
npm ci
npm run dev
```

## Perintah validasi

```bash
npm run lint
npm run typecheck
npm run build
npm run test:py
npm run lint:py
```

Korpus, indeks, query uji, dan hasil evaluasi sudah tersedia di repo. Untuk membentuk
ulang semuanya:

```bash
python scripts/build_dataset.py
python scripts/build_index.py
python -m scripts.run_evaluation --all
```

## Anotasi manusia M9

1. Jalankan `python -m scripts.make_pool` untuk menyimpan pool ke `data/eval/pool/Q*.csv`.
2. Isi kolom `label_a` dan `label_b` dengan grade `0`, `1`, atau `2` oleh dua anotator.
3. Untuk semua baris yang berbeda, isi `adjudicated_grade` melalui adjudikasi kelompok.
4. Jalankan pemeriksaan: `python -m scripts.finalize_qrels --dry-run`.
5. Setelah semua label lengkap, jalankan:
   `python -m scripts.finalize_qrels`
6. Bangun ulang evaluasi:
   `python -m scripts.run_evaluation --all`

Untuk tahap anotasi tunggal oleh satu anggota:

```bash
python -m scripts.finalize_qrels --dry-run --allow-single \
  --annotator-a "Nama — NIM"
python -m scripts.finalize_qrels --allow-single \
  --annotator-a "Nama — NIM"
```

## Struktur utama

- `app/`: halaman Next.js;
- `components/`: komponen UI;
- `api/index.py`: entry FastAPI;
- `ir/`: implementasi preprocessing dan mesin IR;
- `data/`: korpus, indeks, sumber daya, qrels, dan hasil;
- `tests/`: unit dan integration test;
- `docs/`: PRD dan dokumen pendukung laporan.

## Deploy ke Render (gratis)

Repository menyediakan `render.yaml` sebagai Blueprint dengan dua layanan web gratis
di region Singapore:

- `temukerja-api`: FastAPI dan indeks pencarian;
- `temu-kerja`: Next.js, dengan `/api/*` diteruskan ke API secara same-origin.

Build frontend memasang devDependencies secara eksplisit karena loader Tailwind
dibutuhkan saat `next build`, meskipun `NODE_ENV` disetel ke `production`.

Langkah deploy:

1. Push repository ke GitHub.
2. Di Render, pilih **New → Blueprint** dan hubungkan repository.
3. Tinjau Blueprint; pastikan kedua layanan menggunakan plan Free dan region Singapore.
4. Deploy Blueprint dan tunggu kedua layanan berstatus **Live**.
5. Buka URL frontend `temu-kerja` dan periksa `/api/health`; status harus `ok` dengan
   400 dokumen.

Blueprint mengisi `API_HOST` frontend dari hostname publik (`RENDER_EXTERNAL_HOSTNAME`)
layanan API. Jika membuat layanan satu per satu, isi `API_HOST` dengan hostname API saja
(tanpa `https://`), kemudian deploy ulang frontend.

Render Free menidurkan web service yang tidak menerima trafik selama 15 menit. Request
pertama setelah tidur dapat membutuhkan sekitar satu menit untuk membangunkan layanan.
Kuota 750 jam instance gratis per workspace dibagi oleh semua layanan; dua layanan
berarti kuota gabungan dapat habis lebih cepat bila keduanya aktif terus-menerus.

## Deploy ke Vercel

1. Push repository ke GitHub.
2. Impor repository melalui Vercel dan pilih framework Next.js.
3. Deploy dari branch `main`.
4. Verifikasi:
   - `GET /api/health`;
   - pencarian Q01 untuk Boolean, VSM, dan BM25;
   - halaman `/hitung`;
   - halaman `/evaluasi`;
   - Lighthouse untuk target Performance dan Accessibility.

Konfigurasi Vercel tetap tersedia pada `vercel.json`, `.vercelignore`, dan
`.python-version`. Next.js meneruskan `/api/*` ke uvicorn saat development; di production
rewrite ditentukan oleh konfigurasi platform deployment.
