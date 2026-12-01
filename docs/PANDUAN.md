# Panduan TemuKerja

Panduan satu pintu untuk menjalankan, memeriksa, menyelesaikan anotasi (M9), men-deploy ke Render,
dan presentasi. Semua perintah di sini sudah dijalankan di repo ini (Windows 11, Python 3.12,
Node 24). Bagian yang **tidak bisa diuji tanpa akun Render Anda** ditandai ⚠.

## Daftar isi

1. [Status proyek hari ini](#1-status-proyek-hari-ini)
2. [Mulai cepat](#2-mulai-cepat-5-menit)
3. [Memeriksa semuanya sehat](#3-memeriksa-semuanya-sehat)
4. [M9: anotasi manusia, langkah demi langkah](#4-m9-anotasi-manusia-langkah-demi-langkah)
5. [Deploy ke Render](#5-deploy-ke-render)
6. [Hari presentasi](#6-hari-presentasi)
7. [Masalah umum](#7-masalah-umum)
8. [Daftar perintah](#8-daftar-perintah)

---

## 1. Status proyek hari ini

| Bagian | Status | Bukti |
| :-- | :-- | :-- |
| Mesin IR, API, UI (M0–M8) | Selesai | 204 tes Python, ESLint, typecheck, build produksi |
| Reproduksi dari nol | Lolos | Pada clone bersih: korpus, indeks, dan evaluasi identik dengan yang di-commit |
| **M9: anotasi manusia** | **Belum dikerjakan** | **0 dari 469 label berasal dari manusia**; semua baris `ai_draft` |
| Angka evaluasi di halaman Evaluasi | **Belum boleh masuk laporan** | Banner kuning "label draf AI" tampil sampai M9 selesai |
| Halaman Tentang | Nama anggota masih placeholder | Isi `TEAM` di `app/tentang/page.tsx` |
| Laporan PDF, video, slide, dokumen pembagian tugas | Belum ada di repo | Dikerjakan kelompok |

**Satu hal yang menentukan nilai:** rubrik meminta evaluasi dengan penilaian relevansi manusia, dan
ketentuan UAS menyatakan kesimpulan harus berdasar hasil uji. Label draf AI dihitung dari
kecocokan kata (sinyal yang sama dengan yang dipakai VSM dan BM25), jadi angkanya bias ke model
leksikal dan hanya layak untuk menguji pipeline. Bab 4 membuat M9 bisa selesai dalam kira-kira
210 baris per anggota.

---

## 2. Mulai cepat (±5 menit)

**Prasyarat:** Node.js **20.9 atau lebih baru** (syarat Next.js 16), Python 3.12, Git.

Cara termudah memasang Python 3.12 tanpa mengganggu versi lain adalah [uv](https://docs.astral.sh/uv/):

```powershell
uv venv --python 3.12 .venv
```

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
```

Tanpa uv (butuh Python 3.12 terpasang):

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

macOS/Linux: ganti `.venv\Scripts\python.exe` dengan `.venv/bin/python`.

Lalu pasang paket frontend dan jalankan:

```powershell
npm ci
```

```powershell
npm run dev
```

Buka <http://localhost:3000>. Dokumentasi API ada di <http://localhost:3000/api/docs>.

**Tidak perlu mengaktifkan venv.** Semua perintah `npm run ...` memakai `.venv` otomatis lewat
`scripts/py.mjs`. Bila `.venv` belum ada, pesan error-nya menjelaskan cara membuatnya.

Tanda berhasil: titik hijau "Server aktif" di pojok kanan atas, dan pencarian "admin gudang"
mengembalikan 130 lowongan.

---

## 3. Memeriksa semuanya sehat

```powershell
npm run validate
```

Menjalankan berurutan: ESLint, typecheck, ruff (lint dan format), pytest, dan build produksi.
Urutan yang sama dengan CI (`.github/workflows/ci.yml`), jadi bila ini hijau, CI juga hijau.

Memperbaiki format Python otomatis:

```powershell
npm run format:py
```

### Menguji build produksi di laptop (yang dijalankan Render)

Mode dev dan produksi berperilaku berbeda, jadi uji produksi sebelum deploy. Di terminal pertama:

```powershell
node scripts/py.mjs -m uvicorn api.index:app --port 8000
```

Di terminal kedua:

```powershell
$env:API_HOST = "http://127.0.0.1:8000"; npm run build; npm run start
```

Buka <http://localhost:3000/api/health>. Hasilnya harus `"status":"ok"` dengan `"docs":400`.
Setelah selesai: `Remove-Item Env:API_HOST`.

`API_HOST` dibaca saat **build**, bukan saat jalan. Itu sebabnya mengubahnya di Render
mengharuskan deploy ulang frontend.

---

## 4. M9: anotasi manusia, langkah demi langkah

### Aturan emas

1. **Jangan menjalankan `make_pool` atau `draft_qrels` lagi.** Pool yang di-commit sudah valid (tes
   memastikan isinya sama dengan yang dihasilkan kode). Kedua skrip kini menolak menimpa pekerjaan
   anotasi, tetapi tidak ada alasan menjalankannya.
2. **Jangan membuka `data/eval/qrels.csv` selagi menilai.** Isinya draf AI dan akan memengaruhi
   penilaian Anda tanpa disadari.
3. **Jangan menjalankan query yang sedang dinilai di aplikasi.** Pool sengaja diacak dan tanpa
   informasi model; melihat peringkat sistem merusak independensi.
4. **Anotator B tidak boleh melihat label A** pada query ganda (lihat langkah 3).

### Langkah 0: tentukan siapa menilai apa

PRD §8.3 mewajibkan minimal 30% query dinilai oleh dua anotator, dan satu anotator untuk sisanya.
Berkas contoh `data/eval/annotators.example.csv` membagi 469 baris dengan seimbang untuk 3 anggota
(**208 / 200 / 218 baris**), dengan 5 dari 15 query dinilai dua orang (33,5% baris):

| Query | Isi query | Baris | Mengisi `label_a` | Mengisi `label_b` |
| :-- | :-- | --: | :-- | :-- |
| Q01 | admin gudang | 37 | Anggota 1 | **Anggota 2** |
| Q02 | barista part time | 20 | Anggota 2 | |
| Q03 | staff akuntansi pajak | 31 | Anggota 1 | |
| Q04 | kurir motor | 30 | Anggota 2 | |
| Q05 | customer service online shop | 37 | Anggota 1 | |
| Q06 | content creator tiktok | 31 | Anggota 3 | |
| Q07 | sales lapangan | 43 | Anggota 1 | |
| Q08 | perawat klinik | 23 | Anggota 1 | **Anggota 2** |
| Q09 | guru bahasa inggris | 31 | Anggota 3 | |
| Q10 | operator produksi pabrik | 33 | Anggota 3 | |
| Q11 | magang marketing digital | 48 | Anggota 2 | **Anggota 3** |
| Q12 | kasir minimarket | 26 | Anggota 3 | |
| Q13 | rekrutmen hr fresh graduate | 30 | Anggota 2 | |
| Q14 | admin online shop tanpa gudang | 37 | Anggota 3 | **Anggota 1** |
| Q15 | teknisi ac | 12 | Anggota 2 | **Anggota 3** |

Salin lalu ganti "Anggota 1/2/3" dengan `Nama - NIM` yang sama dengan halaman Tentang:

```powershell
Copy-Item data\eval\annotators.example.csv data\eval\annotators.csv
```

Nama di berkas ini yang dicatat ke `qrels.csv`, jadi isinya harus orang yang benar-benar menilai.
Kelompok 2 orang: ubah kolomnya; cukup pastikan 5 query punya `annotator_b`.

**Waktu:** ukur dulu dengan 20 baris pertama. Sebagai gambaran, jika 30 detik per baris maka
±210 baris ≈ 1 jam 45 menit per anggota (ini asumsi, bukan hasil ukur).

### Langkah 1: pahami rubrik

Nilai **0, 1, atau 2** untuk setiap lowongan terhadap *maksud* query, berdasar judul, keahlian, dan
deskripsi (bukan nama perusahaan).

| Nilai | Arti | Contoh untuk Q01 "admin gudang" |
| :-: | :-- | :-- |
| **2** | Peran utama lowongan sesuai maksud query **dan** cocok untuk pemula (0–1 tahun atau magang) | "Admin Gudang", "Staff Administrasi Warehouse" |
| **1** | Sebagian: perannya bersinggungan, atau sesuai tetapi butuh pengalaman lebih tinggi | "Staff Gudang" yang tugasnya sedikit administratif; "Kepala Admin Gudang (3 tahun)" |
| **0** | Kata query muncul kebetulan, atau perannya berbeda | "Admin Keuangan" yang kantornya dekat gudang |

Hanya nilai **2** yang dihitung relevan untuk P@k, MAP, dan MRR (ketat). Nilai ≥ 1 dilaporkan
sebagai analisis sensitivitas. Kasus abu-abu: putuskan bersama, catat di
`data/eval/judgment_notes.md`, lalu pakai konsisten.

### Langkah 2: mengisi berkas

Berkas ada di `data/eval/pool/Q01.csv` ... `Q15.csv`. Isi **hanya** kolom `label_a` (atau
`label_b`) dengan `0`, `1`, atau `2`. Jangan mengubah kolom lain dan jangan mengurutkan baris.

Cara paling aman: **Google Sheets** (File → Import → Upload, edit, lalu File → Download → CSV).
Excel boleh, tetapi:

- Pilih **"CSV UTF-8 (Comma delimited)"**. 105 dari 469 baris berisi emoji dan simbol; "CSV" biasa
  merusaknya. Skrip menolak berkas non-UTF-8 dengan pesan yang jelas, tanpa mengubah apa pun.
- Excel pada Windows berbahasa Indonesia menyimpan dengan titik koma dan BOM. Skrip sudah
  menanganinya, jadi tidak perlu diperbaiki manual.

Label yang salah ketik (misalnya `ya` atau `3`) ditolak dengan menyebut sel persisnya,
misalnya `Q01/JOB-0007 label_a: label harus 0, 1, atau 2; diterima: 'ya'`.

### Langkah 3: query ganda tanpa melihat label A

Untuk Q01, Q08, Q11, Q14, Q15, anotator B mengisi **salinan kosong**, bukan berkas di repo:

1. **Sebelum anotator A mulai**, salin kelima berkas pool ke folder di luar repo, misalnya
   `C:\anotasi-B\Q01_B.csv`. (Bila A sudah commit, ambil versi kosong dari riwayat:
   `git show <commit-sebelum-anotasi>:data/eval/pool/Q01.csv > Q01_B.csv`.)
2. B mengisi kolom `label_b` pada salinan itu. Urutan baris boleh berbeda.
3. Koordinator memasukkan kolom B ke pool resmi (pencocokan lewat `doc_id`):

```powershell
npm run labels:merge -- "C:\anotasi-B\Q01_B.csv" --column label_b
```

Tambahkan `--dry-run` untuk melihat dulu. Skrip berhenti tanpa mengubah apa pun jika ada `doc_id`
yang tidak dikenal (biasanya berkas query yang salah), label di luar 0/1/2, atau label yang
berbeda dengan yang sudah ada (kecuali `--overwrite`). Nomor query dibaca dari nama berkas; bila
tidak terbaca, tambahkan `--query Q01`.

Query yang dinilai satu orang: pemiliknya langsung mengisi `label_a` di berkas repo dan commit
berkasnya sendiri. Karena berkasnya berbeda, tidak ada konflik git.

### Langkah 4: cek progres kapan saja

```powershell
npm run qrels:status
```

Perintah ini hanya membaca. Tabelnya menunjukkan per query: jumlah baris, `label_a` terisi,
`label_b` terisi, dan konflik. Contoh bentuknya:

```text
Query  Baris     A     B  Konflik
Q01       37    37    37        2
Q02       20    20     0        0
```

### Langkah 5: adjudikasi konflik

Baris yang `label_a` dan `label_b`-nya berbeda dicetak di bawah tabel:

```text
Konflik yang perlu adjudikasi (2): isi kolom adjudicated_grade
  Q01/JOB-0004  A=2  B=1
```

Diskusikan bersama, lalu tulis nilai akhirnya di kolom `adjudicated_grade` pada berkas pool itu.
Label A dan B tetap dipertahankan sebagai bukti kesepakatan.

### Langkah 6: finalisasi dan evaluasi ulang

```powershell
npm run qrels:finalize
```

```powershell
npm run eval
```

Perintah pertama menulis `data/eval/qrels.csv` (semua `verified = true`) dan
`data/eval/agreement.json`. Perintah kedua menghitung ulang `data/results/*`. Skrip menolak
finalisasi bila masih ada baris kosong atau konflik; tabel progres yang dicetak di atas pesannya
menunjukkan query mana yang masih kurang.

Hasilnya di halaman **Evaluasi**: banner kuning hilang dan muncul kartu hijau berisi jumlah
dokumen yang dinilai dua anotator, agreement, dan weighted Cohen's κ.

Commit pekerjaan anotasi:

```powershell
git add data/eval data/results
```

```powershell
git commit -m "data(eval): replace ai drafts with human judgments"
```

### Langkah 7: tulis di laporan dengan jujur

- κ dihitung **hanya pada 5 query yang dinilai dua anotator** (±157 baris). Katakan itu; jangan
  menulisnya seolah berlaku untuk seluruh 15 query.
- Sebut keterbatasan: relevansi dinilai pada pool (bukan seluruh korpus, jadi Recall@10 cenderung
  optimis), hanya 15 query, dan penilaian bersifat subjektif.
- Perbarui `docs/ai-disclosure.md` (bagian "Keterbatasan qrels") dan `data/eval/judgment_notes.md`
  (hapus catatan "status draf", tambahkan kasus abu-abu).
- Bila hanya satu orang yang menilai semuanya, `weighted_kappa` bernilai `null` dan kartu hijau
  menyatakan mode anotasi tunggal. Itu jujur tetapi kurang kuat; usahakan memenuhi 5 query ganda.

---

## 5. Deploy ke Render

`render.yaml` mendefinisikan dua layanan gratis di Singapura: `temukerja-api` (FastAPI + indeks)
dan `temu-kerja` (Next.js, meneruskan `/api/*` ke API).

### Langkah

1. Push repo ke GitHub (branch `main`).
2. Di Render: **New → Blueprint**, pilih repo, tinjau kedua layanan (Free, Singapore), lalu deploy.
3. Tunggu keduanya **Live**.

### Yang sudah diperbaiki di `render.yaml` dan `next.config.ts`

| Perubahan | Alasan (terverifikasi) |
| :-- | :-- |
| `PYTHON_VERSION=3.12.8` untuk API | Dokumentasi Render yang saya temukan hanya menyebut variabel ini, tidak menyebut `.python-version`. `pydantic-core 2.33.2` belum punya wheel untuk Python 3.14, jadi versi default yang baru memaksa kompilasi dari sumber. Seluruh 162 tes yang ada saat itu lulus di Python 3.11 maupun 3.12 |
| `proxyTimeout` 120 detik | Next.js menunggu API hanya 30 detik. Layanan gratis butuh ±1 menit untuk bangun, sehingga permintaan pertama setelah idle gagal. Diuji: API yang menjawab setelah 40 detik kini berhasil lewat proxy |
| Peringatan build bila `API_HOST` kosong | Tanpa itu `/api/*` di frontend 404 walau API hidup, dan baru ketahuan setelah deploy |

### Verifikasi setelah deploy (3 menit)

⚠ Bagian ini butuh akun Render Anda.

1. `https://<api>.onrender.com/api/health` → `"status":"ok"`, `"docs":400`.
2. `https://<frontend>.onrender.com/api/health` → **respons yang sama.** Jika `404`, `API_HOST` kosong
   saat build (lihat tabel masalah umum).
3. Buka `/cari`, cari "admin gudang" → 130 lowongan cocok.
4. **Buka langsung** (ketik URL atau tekan refresh, jangan lewat klik)
   `/cari?q=admin+gudang&m=vsm&k=10` dan `/lowongan/JOB-0275` di Chrome Anda. Ini satu-satunya
   jalur yang tidak bisa saya konfirmasi: di panel browser uji saya yang tersembunyi, hard load
   halaman ber-Suspense berhenti di kerangka abu-abu, baik pada build sekarang maupun build M5 lama
   yang dulu berfungsi, jadi kemungkinan besar artefak lingkungan uji. Jika di browser Anda juga
   macet, laporkan.

### Catatan layanan gratis

Layanan gratis tidur setelah idle sekitar 15 menit dan butuh sekitar satu menit untuk bangun
(sesuai README sebelumnya; cek kebijakan Render terbaru). Frontend dan API **bangun sendiri-sendiri**,
jadi permintaan pertama bisa menunggu dua kali. Titik status di header memanggil `/api/health`
sebagai pemanasan.

---

## 6. Hari presentasi

**H-1**

- `npm run validate` hijau; M9 selesai (banner kuning hilang); `npm run eval` sudah dicommit.
- Deploy terbaru Live; verifikasi 4 langkah di atas lolos.
- Isi nama dan NIM di `app/tentang/page.tsx`.
- Latih 20 query acak, termasuk yang salah ketik dan yang berisi operator Boolean.
- Siapkan cadangan lokal: `npm run dev` jalan di laptop presentasi.

**15 menit sebelum**

- Buka URL API lalu URL frontend untuk membangunkan keduanya; cek `/api/health` di frontend.
- Cari satu query agar mesin hangat. Buka tab: Cari, Bandingkan, Lab, Hitung, Evaluasi.

**Bila dosen meminta...**

| Permintaan | Halaman |
| :-- | :-- |
| Query baru yang belum diuji | `/cari` |
| "Kenapa peringkatnya begini?" | Tombol "Kenapa peringkat ini?" di hasil |
| Hitung Precision@5 langsung | `/cari` → "Nilai hasil ini" (P@5, P@10, AP, nDCG, lengkap dengan rumusnya) |
| Perhitungan manual TF-IDF/cosine/BM25 | `/hitung` → "Muat contoh mini": D1 harus 0,346242 |
| Tahap preprocessing | `/lab` |
| Boolean vs VSM vs BM25 | `/bandingkan` |
| Metrik, ablasi, parameter BM25 | `/evaluasi` |
| Asal data dan jumlah per tahap | `/dataset` |

Bila layanan Render lambat: pindah ke cadangan lokal; jangan menunggu di depan penguji.

---

## 7. Masalah umum

| Gejala | Penyebab | Solusi |
| :-- | :-- | :-- |
| `npm run dev`: ".venv ... tidak ditemukan" | venv belum dibuat | Bab 2 |
| `Another next dev server is already running` atau port 3000/8000 terpakai | Di Windows, menghentikan `npm run dev` kadang meninggalkan proses uvicorn/next | Lihat prosesnya: `netstat -ano \| findstr ":3000 :8000"`. Pastikan itu proses proyek ini, lalu `taskkill /PID <pid> /T /F` |
| Build Render API lama atau gagal di `pydantic-core` | Python bawaan Render terlalu baru | Pastikan `PYTHON_VERSION` ada di env layanan API (sudah di `render.yaml`) |
| Frontend `/api/health` → 404, API hidup | `API_HOST` kosong saat build | Di Render, isi `API_HOST` layanan frontend dengan hostname API (`xxx.onrender.com`, atau URL lengkap), lalu **Manual Deploy → Clear build cache & deploy**. Nilai dikunci saat build |
| Permintaan pertama gagal setelah lama idle | API sedang bangun | Tunggu ±1 menit lalu coba lagi; titik status menunjukkan kapan siap |
| `make_pool` / `draft_qrels` menolak berjalan | Penjaga yang disengaja: ada label manusia | Jangan jalankan. `--force` menghapus pekerjaan anotasi |
| `finalize` berkata "bukan UTF-8" | Berkas disimpan sebagai "CSV" biasa dari Excel | Simpan ulang sebagai "CSV UTF-8" atau lewat Google Sheets |
| `finalize` berkata "M9 belum final" | Ada baris kosong atau konflik | `npm run qrels:status`, lalu isi yang kurang |
| Di CI gagal pada format Python | Berkas belum diformat | `npm run format:py` |
| Halaman Evaluasi masih banner kuning | `qrels.csv` masih `ai_draft` | Selesaikan Bab 4, lalu `npm run eval` |

---

## 8. Daftar perintah

| Perintah | Fungsi |
| :-- | :-- |
| `npm run dev` | Frontend (3000) dan API (8000) sekaligus |
| `npm run validate` | Semua pemeriksaan seperti CI |
| `npm run test:py` | Tes Python saja |
| `npm run format:py` | Rapikan format Python |
| `npm run qrels:status` | Progres anotasi per query dan daftar konflik (tidak menulis) |
| `npm run labels:merge -- <berkas> --column label_b` | Gabungkan salinan anotator ke pool |
| `npm run qrels:finalize` | Tulis `qrels.csv` dan `agreement.json` dari label manusia |
| `npm run eval` | Hitung ulang seluruh evaluasi ke `data/results/` |
| `npm run data:build` | Bentuk ulang korpus dari Hugging Face (unduh ±98 MB) |
| `npm run index:build` | Bangun ulang indeks dari korpus |

Untuk `qrels:status` dan `qrels:finalize`, nama anotator cadangan bisa diberikan dengan
`-- --annotator-a "Nama - NIM" --annotator-b "Nama - NIM"`. Bila `data/eval/annotators.csv` ada,
nama di berkas itu yang dipakai per query.
