# PRD — TemuKerja: Mesin Pencari Lowongan Kerja Level Pemula (Information Retrieval, UAS)

| | |
| :-- | :-- |
| **Versi** | 2.0 (menggantikan v1.0 "Mesin Pencari Lowongan Kerja Bidang TI") |
| **Tanggal** | 30 November 2026 |
| **Pemilik** | Daffa (dan anggota kelompok — lihat §20) |
| **Mata kuliah** | Sistem Temu Kembali Informasi — UPN "Veteran" Jakarta, S1 Informatika |
| **Tema UAS** | Tema 4 — Job Information Retrieval |
| **Target capaian** | **Sangat tinggi** (rubrik "Rekomendasi tingkat kompleksitas proyek") |
| **Status** | Draf untuk disetujui sebelum implementasi |

> **Ringkasan perubahan dari v1.0**
> 1. **Studi kasus diganti** dari "lowongan bidang TI" ke "lowongan level pemula lintas bidang". Hasil profiling dataset Glints (§4.2) menunjukkan judul "data analyst" muncul **0 kali** dan "programmer" **5 kali** dari 40.539 lowongan unik, jadi fokus TI tidak bisa dipenuhi. Dataset tetap `alflax77/glints-job-scraping`.
> 2. **Stack diganti** dari React + Vite + FastAPI lokal ke **Next.js (frontend) + FastAPI sebagai Vercel Python Function**, sehingga bisa di-hosting di **Vercel** dalam satu proyek.
> 3. **Target dinaikkan ke "sangat tinggi"**: ditambah **BM25** sebagai model pembanding, **ablasi preprocessing dan pembobotan**, **MAP, MRR, nDCG@10**, halaman **Bandingkan Model**, dan **penilaian relevansi langsung** di UI untuk demo dengan dosen.
> 4. **Spesifikasi UI diperluas** dengan design system dan arah visual yang tidak monoton (§12).
> 5. Ditambah aturan **git dan Conventional Commits** (§17), **deployment Vercel** (§15), dan **rencana pengujian** (§16).

---

## Daftar Isi

1. [Ringkasan dan Latar Belakang](#1-ringkasan-dan-latar-belakang)
2. [Tujuan, Non-Goals, Anti-Goals, Kriteria Keberhasilan](#2-tujuan-non-goals-anti-goals-kriteria-keberhasilan)
3. [Judul Proyek dan Studi Kasus](#3-judul-proyek-dan-studi-kasus)
4. [Dataset](#4-dataset)
5. [Pengguna dan User Stories](#5-pengguna-dan-user-stories)
6. [Functional Requirements — Mesin IR](#6-functional-requirements--mesin-ir)
7. [Contoh Perhitungan Manual (Fixture Validasi)](#7-contoh-perhitungan-manual-fixture-validasi)
8. [Rencana Evaluasi](#8-rencana-evaluasi)
9. [Eksperimen Tambahan (Capaian Sangat Tinggi)](#9-eksperimen-tambahan-capaian-sangat-tinggi)
10. [Arsitektur dan Tech Stack](#10-arsitektur-dan-tech-stack)
11. [Spesifikasi API](#11-spesifikasi-api)
12. [Desain UI/UX](#12-desain-uiux)
13. [Non-Functional Requirements](#13-non-functional-requirements)
14. [Struktur Repo](#14-struktur-repo)
15. [Deployment ke Vercel](#15-deployment-ke-vercel)
16. [Strategi Pengujian](#16-strategi-pengujian)
17. [Alur Kerja Git dan Conventional Commits](#17-alur-kerja-git-dan-conventional-commits)
18. [Milestone Implementasi](#18-milestone-implementasi)
19. [Pemetaan Rubrik dan Checklist Ketentuan UAS](#19-pemetaan-rubrik-dan-checklist-ketentuan-uas)
20. [Luaran, Timeline, dan Pembagian Peran](#20-luaran-timeline-dan-pembagian-peran)
21. [Risiko dan Mitigasi](#21-risiko-dan-mitigasi)
22. [Etika, Lisensi, dan Pengungkapan AI](#22-etika-lisensi-dan-pengungkapan-ai)
23. [Pertanyaan Terbuka dan Keputusan yang Diambil](#23-pertanyaan-terbuka-dan-keputusan-yang-diambil)
24. [Glosarium](#24-glosarium)
25. [Referensi](#25-referensi)

---

## 1. Ringkasan dan Latar Belakang

**TemuKerja** adalah mesin pencari lowongan kerja berbahasa Indonesia untuk **pencari kerja pemula**: lulusan SMA/SMK, D3, atau S1 yang baru lulus, dengan pengalaman 0–1 tahun, atau yang mencari magang. Korpusnya sekitar **400 lowongan nyata dari Glints** yang tersebar di 10 bidang pekerjaan. TemuKerja membandingkan tiga model retrieval yang **ditulis sendiri** di Python:

1. **Boolean Retrieval** (AND, OR, NOT, kurung),
2. **Vector Space Model** (TF-IDF + Cosine Similarity),
3. **Okapi BM25** (pembanding untuk capaian "sangat tinggi").

Aplikasinya adalah web app Next.js yang memanggil API Python (FastAPI) dan di-hosting di Vercel. Selain halaman pencarian, aplikasi punya halaman yang membuka "isi mesinnya": Lab Preprocessing, Hitung Manual (TF-IDF, cosine, dan BM25 langkah demi langkah), Bandingkan Model, Evaluasi, dan Dataset. Dengan begitu dosen bisa memeriksa setiap angka tanpa membuka kode.

### 1.1 Latar belakang

Pencari kerja pemula adalah kelompok yang paling banyak melamar tapi paling sedikit pengalaman memilah lowongan. Deskripsi lowongan panjang, tidak seragam, bercampur Indonesia dan Inggris ("part time", "fresh graduate", "content creator"), dan penuh singkatan ("SMA/SMK", "SIM C", "min. 1 thn"). Pencarian kata kunci biasa punya dua masalah:

- **Terlalu kaku.** "admin gudang" tidak menemukan lowongan "staf administrasi gudang" karena beda bentuk kata.
- **Tidak diperingkat.** Lowongan yang hanya sekali menyebut "gudang" di alamat kantor dianggap sama cocoknya dengan lowongan "Admin Gudang".

Pembobotan istilah (TF-IDF, BM25) dan pemeringkatan berbasis kemiripan bisa mengurutkan lowongan menurut kedekatannya dengan kebutuhan pengguna, sekaligus menunjukkan **mengapa** sebuah lowongan ada di urutan atas.

### 1.2 Rumusan masalah

1. Bagaimana menyiapkan teks lowongan (campuran Indonesia–Inggris, singkatan, karakter rusak hasil scraping) agar layak diindeks?
2. Bagaimana Boolean Retrieval, VSM, dan BM25 mengambil serta mengurutkan lowongan untuk kebutuhan informasi yang sama?
3. Seberapa baik tiap model, diukur dengan Precision@5, Precision@10, Recall@10, MAP, MRR, dan nDCG@10 pada 15 query uji?
4. Tahap preprocessing dan varian pembobotan mana (normalisasi, stopword, stemming, varian TF/IDF, parameter BM25) yang paling memengaruhi kualitas hasil?

### 1.3 Ruang lingkup

**Termasuk:** pembentukan korpus dari dataset publik, preprocessing lengkap, indeks terbalik, Boolean, VSM, BM25, ranking Top-k dengan tie-breaking, evaluasi dengan relevance judgment, ablasi, aplikasi web di Vercel, README, materi pendukung laporan (tabel, diagram, contoh hitung manual), dan pengungkapan AI.

**Tidak termasuk:** crawling real-time, akun dan login pengguna, unggah CV atau rekomendasi personal, model neural atau embedding sebagai model utama, database server, dan pembuatan video atau slide presentasi (dikerjakan kelompok; PRD hanya menyiapkan bahannya).

---

## 2. Tujuan, Non-Goals, Anti-Goals, Kriteria Keberhasilan

Proyek dianggap berhasil bila seluruh syarat wajib UAS terpenuhi, setiap angka evaluasi bisa ditelusuri sampai ke perhitungan manualnya, dan aplikasi bisa dibuka dari URL Vercel saat presentasi.

### 2.1 Tujuan

| ID | Tujuan | Ketentuan UAS |
| :-- | :-- | :-- |
| G1 | Korpus ±400 lowongan level pemula yang bersih, tanpa duplikat, bersumber jelas, dan bisa dibentuk ulang dengan satu skrip (seed tetap) | C.4, E.1 |
| G2 | Preprocessing lengkap (pembersihan, case folding, normalisasi, tokenisasi, stopword, stemming), dengan keluaran tiap tahap terlihat di UI | E.2 |
| G3 | Tiga model retrieval yang ditulis sendiri: Boolean, VSM (TF, IDF, TF-IDF, cosine), dan BM25 | E.3, tingkat "sangat tinggi" |
| G4 | Ranking dengan skor, Top-5 dan Top-10, serta tie-breaking yang deterministik dan terlihat di UI | E.4 |
| G5 | Evaluasi 15 query dengan relevance judgment berkriteria: P@5, P@10, R@10, AP, MAP, MRR, nDCG@10, perbandingan Boolean vs VSM vs BM25, dan ablasi | E.5, tingkat "sangat tinggi" |
| G6 | Aplikasi web dengan UI yang hidup dan tidak monoton, di-hosting di Vercel, dan bisa dijalankan lokal dari README | C.3, E.6, H.7 |
| G7 | Riwayat git yang rapi dengan Conventional Commits sebagai bukti proses dan kontribusi | C.7, C.8 |

### 2.2 Non-goals

- Bersaing dengan mesin pencari komersial dalam hal kecepatan, skala, atau kesegaran data.
- Mengejar angka evaluasi setinggi mungkin. Hasil yang jujur dengan analisis lebih penting daripada angka bagus.
- Skalabilitas ke jutaan dokumen. Desainnya cukup untuk ratusan sampai beberapa ribu dokumen di memori.

### 2.3 Anti-goals (dianggap gagal walau aplikasinya jalan)

- Pembobotan dan cosine hanya memanggil `TfidfVectorizer` atau `rank_bm25` tanpa bisa dijelaskan. Library seperti itu **hanya** boleh dipakai di unit test sebagai pembanding.
- Evaluasi tanpa relevance judgment manusia, atau kesimpulan yang hanya berbunyi "sistem berhasil berjalan".
- Label relevansi draf buatan AI dipakai di laporan tanpa diverifikasi anggota (lihat §8.4 dan §22).
- UI yang cantik tapi menyembunyikan proses. Setiap skor harus bisa diklik sampai ke rinciannya.
- Aplikasi yang hanya jalan di satu laptop.

### 2.4 Kriteria keberhasilan terukur

| Kriteria | Target | Cara memeriksa |
| :-- | :-- | :-- |
| Dokumen terindeks | ≥ 300 (target 400) | `GET /api/stats`, halaman Dataset |
| Query uji | ≥ 10 (target 15) | `data/eval/queries.csv` |
| Kecocokan dengan hitung manual | selisih < 1e-6 untuk fixture §7 dan untuk 1 query × ≥ 3 dokumen korpus | `pytest tests/test_manual_calc.py`, halaman Hitung Manual |
| Latensi pencarian (server, panas) | p95 < 300 ms | field `took_ms` di respons API |
| Cold start Vercel | < 3 detik sampai respons pertama | uji manual setelah deploy |
| Waktu muat halaman pertama | LCP < 2,5 detik di 4G | Lighthouse |
| Lighthouse | Performance ≥ 85, Accessibility ≥ 95 | Lighthouse di URL produksi |
| Cakupan tes modul `ir/` | ≥ 85% baris | `pytest --cov=ir` |
| Reproduksibilitas | clone → jalan lokal dalam ≤ 5 perintah | uji di laptop anggota lain |
| Kesepakatan anotator | Cohen's κ dilaporkan (target ≥ 0,6) | `scripts/run_evaluation.py` |
| P@10 rata-rata model terbaik | ≥ 0,60 (patokan indikatif, bukan syarat) | halaman Evaluasi |

Target P@10 hanya patokan awal. Bila tidak tercapai, laporan menganalisis penyebabnya. Kriteria relevansi tidak boleh diubah demi mengejar angka.

---

## 3. Judul Proyek dan Studi Kasus

### 3.1 Judul

Sesuai catatan Bagian D ketentuan UAS, judul harus menyebut objek pencarian, algoritma utama, dan konteks penerapan:

> ***TemuKerja: Sistem Temu Kembali Lowongan Kerja Level Pemula Berbahasa Indonesia Menggunakan Boolean Retrieval, Vector Space Model (TF-IDF dan Cosine Similarity), dan Okapi BM25 pada Data Lowongan Glints***

Alternatif yang lebih pendek:

- *Mesin Pencari Lowongan Kerja untuk Lulusan Baru dengan Perbandingan Boolean Retrieval, VSM TF-IDF, dan BM25.*
- *Pemeringkatan Lowongan Kerja Level Pemula Berbasis Cosine Similarity dan BM25 dengan Penjelasan Skor per Istilah.*

Sebelum mulai, periksa ke dosen atau daftar kelompok bahwa judul ini belum dipakai kelompok lain.

### 3.2 Studi kasus

**Rani**, 22 tahun, lulusan D3 Akuntansi di Bekasi, belum punya pengalaman kerja. Ia mengetik **"staff akuntansi pajak"** atau **"admin gudang bekasi"** dan ingin melihat lowongan yang paling cocok, beserta alasan kenapa lowongan itu ada di atas. **Bima**, lulusan SMK, ingin menyaring secara tegas: **`kurir AND motor AND NOT malam`**.

### 3.3 Mengapa level pemula lintas bidang

- **Sesuai data.** Dataset berisi ±19 ribu baris dengan `experience_level = "0-1 years"` dan 1.811 baris `INTERNSHIP`, tersebar di bidang admin, sales, F&B, gudang, akuntansi, CS, dan lainnya (§4.2).
- **Bahan analisis kaya.** Ada query yang ambigu lintas bidang ("admin" bisa admin gudang, admin keuangan, atau admin online shop), istilah campur bahasa ("part time" vs "paruh waktu"), dan singkatan ("CS", "SPG", "SIM C"). Ini bahan bagus untuk analisis kesalahan ranking dan ablasi normalisasi.
- **Relevansi bisa dinilai mahasiswa.** Peran-peran ini mudah dipahami semua anggota, sehingga penilaian relevansi lebih konsisten.

### 3.4 Pembeda dari kelompok lain

Kelompok lain bisa saja memakai dataset yang sama. Pembedanya ada di kerja kelompok sendiri:

1. Aturan sampling (10 bidang × 40 dokumen, level pemula, seed 42) yang didokumentasikan.
2. Kamus normalisasi khusus domain lowongan pemula (§6.1.3).
3. Query uji dan relevance judgment buatan sendiri dengan kriteria tertulis.
4. Fitur khas: penjelasan kontribusi skor per istilah, Bandingkan Model tiga kolom, penilaian relevansi langsung di UI, dan Hitung Manual interaktif.

---

## 4. Dataset

### 4.1 Sumber

| Atribut | Nilai |
| :-- | :-- |
| Nama | Glints Indonesia Job Postings — [`alflax77/glints-job-scraping`](https://huggingface.co/datasets/alflax77/glints-job-scraping) |
| Lisensi (dataset card) | MIT |
| Cara memuat | `from datasets import load_dataset; ds = load_dataset("alflax77/glints-job-scraping")` |
| Berkas | `glints_dataset.csv`, 98.468.638 byte (≈ 98 MB), satu split `train` |
| Jumlah baris | **75.748** (tercatat di dataset viewer dan sudah diverifikasi dengan mengunduh berkasnya) |
| Bahasa | Indonesia (mayoritas) dan Inggris |
| Metode pengumpulan (dataset card) | Scraping Glints Indonesia untuk mata kuliah *Analitik Big Data*: reverse-engineering endpoint GraphQL tidak resmi dan parsing HTML dengan BeautifulSoup4 |
| Catatan dari card | "dataset contains multiple duplicate data as the jobs may fall into multiple job categories" |

### 4.2 Hasil profiling (diverifikasi 30 Nov 2026)

Profiling dilakukan dengan mengunduh `glints_dataset.csv` lalu membacanya dengan Python. Angka ini menjadi dasar keputusan di PRD.

| Hal | Temuan | Konsekuensi desain |
| :-- | :-- | :-- |
| Kolom | 12: `job_title`, `company_name`, `location`, `job_type`, `experience_level`, `education_req`, `salary_range`, `job_requirements`, `job_responsibilities`, `posted_date`, `source_platform`, `category_scraped` | dipetakan di §4.3 |
| Duplikat | 75.748 baris → **40.539** unik (kunci: judul + perusahaan + 200 karakter pertama deskripsi) | dedup wajib sebelum sampling |
| `category_scraped` | 258 kategori; terbesar Customer Service (1.740), Administrative & HR (1.650), Housekeeping & Welfare (1.560) | dikelompokkan ke 10 bidang (§4.4) |
| Lowongan TI | judul "data analyst" **0**, "programmer" **5**, "IT support" 17; "developer" 683, tetapi hampir semuanya *Business Development* | **studi kasus TI dibatalkan** dan diganti level pemula |
| `experience_level` | 1-3 years 45.053; **0-1 years 19.149**; 3-5 years 6.439; 0-50 years 3.616; lainnya < 1.400 | filter utama: `0-1 years` |
| `job_type` | FULL_TIME 63.536; CONTRACT 6.590; PART_TIME 1.972; PROJECT_BASED 1.839; **INTERNSHIP 1.811** | INTERNSHIP ikut disertakan; dipakai sebagai filter UI |
| `education_req` | HIGH_SCHOOL 42.585; BACHELOR_DEGREE 16.477; DIPLOMA 12.478; lainnya kecil | filter UI dan metadata |
| `job_responsibilities` | 1.103 kosong; median ±887 karakter (±117 kata); maksimum 9.652 karakter | buang yang kosong atau < 60 kata |
| `job_requirements` | daftar tag keahlian dipisah koma, median 70 karakter (contoh: "Sales and Marketing, Communication Skills, …") | diindeks dan sangat informatif |
| `salary_range` | 9.705 kosong; juga ada string `"None"` | ditampilkan bila ada; `"None"` dianggap kosong |
| `posted_date` | ISO 8601, sebagian besar Mei–Juni 2026 | tie-breaking dan tampilan "diposting X hari lalu" |
| Kualitas teks | ada karakter pengganti `U+FFFD` ("21�30 tahun"), bullet, dan teks tanpa jeda baris | ditangani di tahap pembersihan (§6.1) |
| Ketidakcocokan metadata | card menulis `size_categories: 1K<n<10K`, padahal berkasnya berisi 75.748 baris | dicatat di Bab III laporan sebagai catatan kualitas sumber |

### 4.3 Pemetaan kolom ke skema korpus

| Kolom sumber | Kolom korpus | Diindeks? | Catatan |
| :-- | :-- | :-- | :-- |
| — | `doc_id` | — | `JOB-0001` … `JOB-0400`, urut setelah sampling (stabil karena seed tetap) |
| `job_title` | `title` | ya | bobot judul ×2 dibandingkan di eksperimen §9 (bukan default) |
| `job_requirements` | `skills` | ya | dipisah koma, juga ditampilkan sebagai chip |
| `job_responsibilities` | `description` | ya | isi utama |
| `company_name` | `company` | tidak | ditampilkan |
| `location` | `location` | tidak | filter UI |
| `job_type` | `job_type` | tidak | filter UI (FULL_TIME, PART_TIME, CONTRACT, INTERNSHIP, PROJECT_BASED) |
| `experience_level` | `experience` | tidak | metadata |
| `education_req` | `education` | tidak | filter UI |
| `salary_range` | `salary` | tidak | tampilan; `"None"` → kosong |
| `posted_date` | `posted_at` | tidak | tie-breaking (c) |
| `category_scraped` | `category_raw` | tidak | provenance |
| (turunan) | `bidang` | tidak | salah satu dari 10 bidang (§4.4); untuk sampling, filter, dan warna UI, **tidak** dipakai sebagai kunci relevansi supaya evaluasi tidak melingkar |
| (turunan) | `text` | — | `title + "\n" + skills + "\n" + description`, teks yang diindeks |

### 4.4 Sepuluh bidang dan aturan sampling

| Kode | Bidang | Contoh `category_scraped` yang dipetakan |
| :-- | :-- | :-- |
| ADM | Administrasi & SDM | Administrative & HR, Administrative Staff, Administrative, Human Resources, Recruiter, Data Entry Clerk |
| SLS | Sales & Business Development | Sales, Sales Operations, Sales Representative, Business Development (& Sales/Executive), Field Collector |
| MKT | Marketing & Konten | Marketing, Marketing Professionals, Digital Marketing Specialist, Content Creator, Livestreamer, Arts Media & Communications |
| FIN | Akuntansi & Keuangan | Accounting, Accountant, Tax Accountant |
| CSR | Layanan Pelanggan & Ritel | Customer Service (Representative), Operations & Customer Service, Retail, Store Crew, Cashier, Host |
| FNB | Makanan & Minuman | Barista, Kitchen Staff, Chef, Waitress & Waiter, Food Beverage & Restaurant |
| LOG | Logistik & Gudang | Storage, Warehouse Clerk, Supply Chain Logistics & Transportation, Logistics Driver, Driver / Motorcycle Courier |
| PRD | Produksi & Teknik | Manufacturing & Production, Production & Operations, Machine Operator, Maintenance Engineer, Technician & General Worker, Mechanic |
| KES | Kesehatan & Kecantikan | Healthcare, Nurse, Nursing & Medical Support, Personal Care Health & Beauty, Nutrition & Rehabilitation |
| EDU | Pendidikan & Pelatihan | Teacher, Education & Training, IT Trainer |

Pemetaan lengkap disimpan di `data/resources/bidang_map.json` dan difinalkan di Milestone M1. Kategori yang tidak terpetakan tidak ikut sampling.

**Pipeline `scripts/build_dataset.py`** (deterministik, `SEED = 42`):

1. **Unduh** lewat `datasets.load_dataset("alflax77/glints-job-scraping")`. Bila gagal, pakai fallback unduhan langsung `resolve/main/glints_dataset.csv`. Simpan salinan ke `data/raw/glints_dataset.csv` (diabaikan git), lalu tulis `data/raw/SOURCE.json` berisi URL, tanggal unduh, SHA-256, dan jumlah baris (di-commit).
2. **Profiling**: tulis `data/processed/profile.json` (nilai kosong, distribusi, panjang teks) untuk halaman Dataset dan Bab III.
3. **Bersihkan**: buang baris dengan judul kosong, deskripsi kosong, atau deskripsi < 60 kata; ubah `salary_range == "None"` menjadi kosong.
4. **Dedup**: kunci = `lower(title) | lower(company) | sha1(normalize_ws(description))`. Simpan baris pertama dan gabungkan `category_raw` dari baris duplikat.
5. **Filter level pemula**: `experience_level == "0-1 years"` **atau** `job_type == "INTERNSHIP"`.
6. **Petakan bidang** dengan `bidang_map.json`.
7. **Sampling berstrata**: 40 dokumen per bidang (`random.Random(SEED)`). Bila sebuah bidang kurang dari 40, kekurangannya diisi merata dari bidang lain, dan jumlah akhir per bidang dicatat.
8. **Anonimisasi**: hapus email, nomor telepon/WhatsApp, dan URL dari teks; ganti dengan token `[kontak]`.
9. **Simpan** `data/processed/corpus.csv` (UTF-8, di-commit, ±400 baris) dan `data/processed/samples_before_after.json` (5 contoh untuk laporan, E.1.5).

Semua angka hasil (jumlah per tahap filter) dicetak ke konsol dan disimpan di `data/processed/build_log.json` agar bisa dikutip di laporan.

### 4.5 Alternatif bila sumber bermasalah

| Alternatif | Penilaian |
| :-- | :-- |
| Snapshot `data/raw/` milik kelompok | dipakai bila dataset di Hugging Face dihapus; SHA-256 di `SOURCE.json` membuktikan berkasnya sama |
| [RantiRepo/job-classification-dataset](https://huggingface.co/datasets/RantiRepo/job-classification-dataset) | tidak dipilih: dataset card kosong dan lisensi tidak tercantum |
| LinkedIn Job Postings (Kaggle) | cadangan terakhir: berbahasa Inggris, jadi stopword dan stemmer harus diganti |

---

## 5. Pengguna dan User Stories

Aplikasi melayani tiga peran:

- **Pencari kerja pemula** sebagai pengguna produk,
- **Dosen penguji** sebagai pengguna saat demo, yang berhak memberi query baru dan meminta bukti perhitungan,
- **Anggota kelompok** sebagai pengembang dan anotator.

| ID | Sebagai | Saya ingin | Agar | Prioritas |
| :-- | :-- | :-- | :-- | :-- |
| US1 | Pencari kerja | mengetik query bebas dan memilih metode (Boolean / VSM / BM25) | melihat lowongan terurut beserta skor dan peringkat | P0 |
| US2 | Pencari kerja | memakai query Boolean dengan AND, OR, NOT, dan kurung (juga DAN/ATAU/BUKAN) | menyaring lowongan secara tegas | P0 |
| US3 | Pencari kerja | memilih Top-5 atau Top-10 | mengatur banyaknya hasil | P0 |
| US4 | Pencari kerja | melihat kata yang cocok (di-highlight) dan kontribusi skor per istilah | paham kenapa sebuah lowongan ada di atas | P0 |
| US5 | Pencari kerja | menyaring menurut bidang, tipe pekerjaan, pendidikan, dan lokasi | mempersempit hasil | P1 |
| US6 | Pencari kerja | membuka detail lengkap lowongan | menilai kecocokan | P1 |
| US7 | Dosen | memasukkan query baru yang belum diuji | menguji sistem secara langsung | P0 |
| US8 | Dosen | melihat keluaran setiap tahap preprocessing untuk teks apa pun | menilai implementasi preprocessing | P0 |
| US9 | Dosen | melihat TF, DF, IDF, bobot, norma, dot product, dan cosine (serta rincian BM25) untuk satu query dan beberapa dokumen | memvalidasi implementasi VSM | P0 |
| US10 | Dosen | melihat tabel P@5, P@10, R@10, MAP, MRR, nDCG, perbandingan model, dan ablasi | menilai evaluasi | P0 |
| US11 | Dosen | menandai hasil query baru sebagai relevan atau tidak dan langsung melihat P@5 serta P@10 | menguji kemampuan evaluasi saat presentasi (rekomendasi dosen di PDF) | P0 |
| US12 | Dosen | melihat hasil Boolean, VSM, dan BM25 berdampingan untuk query yang sama | membandingkan model secara kualitatif | P1 |
| US13 | Anggota | menjalankan ulang pembentukan dataset, indeks, dan seluruh evaluasi dengan satu perintah | hasil bisa direproduksi | P0 |
| US14 | Anggota | menilai pool dokumen per query lewat CSV atau halaman anotasi lokal | menyusun qrels dengan cepat dan konsisten | P1 |
| US15 | Siapa pun | membuka aplikasi dari URL publik di HP atau laptop | demo tanpa instalasi | P0 |

**Arti prioritas.** P0 = syarat wajib UAS atau syarat demo, dan tidak boleh dipotong. P1 = penguat nilai dan kemudahan demo. P2 = dikerjakan bila waktu tersisa: ekspor CSV hasil pencarian, perluasan query dengan sinonim, command palette (Ctrl+K), dan riwayat pencarian di localStorage.

---

## 6. Functional Requirements — Mesin IR

**Prinsip utama.** Semua algoritma inti (preprocessing selain stemmer, indeks, Boolean, TF-IDF, cosine, BM25, ranking, metrik) **ditulis sendiri dalam Python murni** di paket `ir/`. Library hanya dipakai untuk stemming (PySastrawi), membaca data (`datasets`/`csv`), web API (FastAPI), dan **pengujian silang** (scikit-learn, `rank_bm25`) di folder `tests/`, sesuai butir C.6.

Python murni dipilih alih-alih NumPy karena tiga alasan: setiap baris rumus bisa dibaca dan dijelaskan saat tanya jawab, ukuran bundle Vercel lebih kecil, dan dengan ±400 dokumen kecepatannya sudah lebih dari cukup.

### 6.1 Preprocessing

Pipeline yang **sama persis** dipakai untuk dokumen dan query, lewat satu fungsi `ir.preprocess.analyze(text, options)`. Setiap tahap bisa dimatikan lewat `options` untuk ablasi dan untuk Lab Preprocessing.

| No | Tahap | Aturan | Pengaruh pada retrieval |
| :-- | :-- | :-- | :-- |
| 1 | **Pembersihan** | decode entitas HTML; ganti `U+FFFD` dan tanda pisah aneh dengan spasi; hapus URL, email, dan nomor telepon; hapus bullet (•, ▪, -, *, ✓); rapikan spasi | mencegah token sampah ("21�30") masuk indeks |
| 2 | **Case folding** | `str.lower()` | "Admin" dan "admin" jadi satu istilah |
| 3 | **Normalisasi** | kamus frasa dan kata di `data/resources/normalization.csv`, dijalankan **sebelum** tokenisasi untuk frasa dan sesudahnya untuk kata (§6.1.3) | menyatukan variasi tulisan dan bahasa ("part time" = "paruh waktu") dan menyelamatkan istilah bersimbol |
| 4 | **Tokenisasi** | regex `[a-z0-9]+`; token alfanumerik dipertahankan (s1, d3, sim); angka murni dibuang kecuali yang ada di whitelist kamus | menentukan satuan istilah |
| 5 | **Stopword removal** | gabungan stopword Sastrawi (Indonesia) + daftar stopword Inggris (salinan daftar NLTK, disimpan sebagai berkas teks) + stopword domain (§6.1.4); semua disimpan di `data/resources/stopwords_*.txt` | mengurangi noise dan ukuran indeks |
| 6 | **Stemming** | PySastrawi (algoritma Nazief–Adriani yang diperluas / ECS) dengan cache `lru_cache` per kata; token di `data/resources/stem_exceptions.txt` tidak di-stem | "melayani" dan "pelayanan" jadi "layan", sehingga recall naik; tetapi bisa terjadi over-stemming, misalnya "pengalaman" jadi "alam" (kasus ini diverifikasi di M2 dan dianalisis di laporan) |

#### 6.1.1 Keluaran yang dilacak

`analyze()` mengembalikan objek `Analysis` berisi keluaran **setiap tahap** (teks bersih, hasil case folding, hasil normalisasi beserta daftar aturan yang terpakai, token, token yang dibuang sebagai stopword, dan pasangan token→stem). Halaman Lab Preprocessing dan respons `/api/search` (bagian `query_analysis`) memakai objek ini.

#### 6.1.2 Contoh ilustrasi

Contoh ini hanya menggambarkan bentuk keluaran. Keluaran aktual dari dokumen korpus ditampilkan di Lab Preprocessing dan disimpan di `samples_before_after.json`.

| Tahap | Hasil |
| :-- | :-- |
| Teks mentah | `Dibutuhkan Segera!!! Admin Gudang (Fresh Graduate) – Pria/Wanita usia 21�30 thn, min. SMA/SMK, bisa Part-Time. Hub: 0812-xxxx` |
| Pembersihan | `Dibutuhkan Segera Admin Gudang Fresh Graduate Pria/Wanita usia 21 30 thn min. SMA/SMK bisa Part-Time. Hub:` |
| Case folding | `dibutuhkan segera admin gudang fresh graduate pria/wanita usia 21 30 thn min. sma/smk bisa part-time. hub:` |
| Normalisasi | `dibutuhkan segera admin gudang freshgraduate pria wanita usia 21 30 tahun minimal sma smk bisa parttime hub` |
| Tokenisasi | `dibutuhkan, segera, admin, gudang, freshgraduate, pria, wanita, usia, tahun, minimal, sma, smk, bisa, parttime, hub` |
| Stopword removal | `admin, gudang, freshgraduate, pria, wanita, usia, sma, smk, parttime` |
| Stemming | `admin, gudang, freshgraduate, pria, wanita, usia, sma, smk, parttime` |

#### 6.1.3 Kamus normalisasi (awal; diperluas setelah profiling M1)

| Variasi | Bentuk normal | Alasan |
| :-- | :-- | :-- |
| part time, part-time, parttime, paruh waktu | `parttime` | campur bahasa |
| full time, full-time, penuh waktu | `fulltime` | campur bahasa |
| fresh graduate, fresh grad, freshgrad, lulusan baru | `freshgraduate` | sinonim |
| tanpa pengalaman, no experience, non pengalaman | `tanpapengalaman` | sinyal penting bagi pemula |
| online shop, olshop, toko online | `onlineshop` | sinonim |
| content creator, kreator konten | `contentcreator` | frasa |
| customer service | `customerservice` | frasa ("cs" sendiri dinormalisasi hanya bila berdiri sendiri) |
| spg, spb, spg/spb | `spg`, `spb` | pemisahan simbol |
| sim a, sim c | `sima`, `simc` | token pendek yang bermakna |
| sma/smk, sma / smk | `sma smk` | pemisahan simbol |
| s1, d3, d4 | tetap | dipertahankan (alfanumerik) |
| work from home, wfh, remote | `wfh` | sinonim |
| yg, dgn, utk, thn, min., pengalaman min | yang, dengan, untuk, tahun, minimal | singkatan informal |
| ms office, microsoft office | `msoffice` | frasa |
| e-commerce, ecommerce | `ecommerce` | simbol |

Setiap pemakaian aturan dicatat di `Analysis.normalization_hits`, sehingga UI bisa menampilkan "aturan normalisasi yang terpakai".

#### 6.1.4 Stopword domain

`lowongan, loker, dibutuhkan, segera, dicari, kualifikasi, persyaratan, syarat, deskripsi, pekerjaan, tanggung, jawab, job, description, requirements, responsibilities, pt, cv, tbk, perusahaan, kami, kandidat, pelamar, lamaran, apply, kirim, hub, hubungi, info, kontak, benefit*`

> \* `benefit` dan kata sejenis tidak otomatis dibuang. Keputusannya diambil berdasarkan profiling DF di M1. Aturannya: kata dengan DF > 80% korpus menjadi kandidat stopword, lalu ditinjau manual dan dicatat di `docs/preprocessing-decisions.md`.

#### 6.1.5 Keputusan yang dibuktikan lewat eksperimen

Apakah stemming Sastrawi menaikkan atau justru menurunkan MAP, mengingat banyak istilah Inggris dan nama alat ("excel", "canva", "tiktok")? Apakah normalisasi frasa berpengaruh? Keduanya dijawab dengan ablasi di §9.

### 6.2 Indeks

- **Indeks terbalik**: `term → {doc_id: tf}`, ditambah `df[term]`, `doc_len[doc_id]` (jumlah token setelah preprocessing), `avgdl`, `N`, dan kosakata terurut.
- **Prakomputasi VSM**: `idf[term]`, bobot TF-IDF per (term, doc) yang disimpan di postings, dan `doc_norm[doc_id]`.
- **Prakomputasi BM25**: `idf_bm25[term]`. Komponen panjang dokumen dihitung saat query.
- **Indeks per konfigurasi**: indeks utama (`default`) dipakai aplikasi. Indeks ablasi dibangun on-the-fly oleh skrip evaluasi dan tidak di-deploy.
- **Format**: `data/index/default.json` (JSON terkompresi gzip bila > 2 MB) berisi metadata `config_hash`, `built_at`, `corpus_sha256`. Backend menolak memakai indeks yang `corpus_sha256`-nya tidak cocok dengan `corpus.csv`, dan memberi pesan untuk menjalankan `build_index.py`.
- **Dibangun oleh** `scripts/build_index.py` dan di-commit, karena Vercel tidak menjalankan skrip Python saat build. Backend lokal bisa membangun ulang indeks bila berkasnya tidak ada.
- Ketiga model memakai indeks yang sama, sehingga perbedaan hasil murni berasal dari model.

### 6.3 Model 1 — Boolean Retrieval

- **Operator**: `AND`, `OR`, `NOT` (tidak peka huruf besar-kecil), alias Indonesia `DAN`, `ATAU`, `BUKAN`, simbol alternatif `&&`, `||`, `!` / `-istilah`, serta tanda kurung.
- **Prioritas**: `NOT` > `AND` > `OR`. Dua istilah berdampingan tanpa operator dianggap `AND`.
- **Frasa** dalam tanda kutip (`"admin gudang"`) diperlakukan sebagai AND dari istilah-istilahnya. Pencocokan frasa posisional **tidak** didukung, dan hal ini dicatat sebagai keterbatasan.
- **Algoritma**: lexer → validasi sintaks → konversi ke postfix (shunting-yard) → evaluasi stack dengan operasi himpunan pada postings: AND = irisan, OR = gabungan, NOT = himpunan semua dokumen dikurangi postings.
- **Preprocessing istilah**: setiap operand melewati `analyze()` (normalisasi + stopword + stem). Bila sebuah operand habis jadi stopword, operand itu **dihapus beserta operatornya**, lalu UI menampilkan peringatan ("'yang' diabaikan karena stopword"). Bila satu operand menghasilkan beberapa token (misalnya kata majemuk setelah normalisasi), token-token itu digabung dengan AND.
- **Kesalahan sintaks** (kurung tidak seimbang, operator menggantung, query kosong) menghasilkan `400` dengan `position` karakter yang salah, dan UI menggarisbawahi posisi itu.
- **Keluaran**: himpunan dokumen yang memenuhi kondisi, `total_matches`, tanpa skor. Daftar diurutkan menurut `doc_id` naik dan diberi label "tidak diperingkat". Top-k hanya memotong tampilan.
- **Opsi P1, "urutkan hasil Boolean dengan BM25"**: hasil Boolean di-rerank dengan skor BM25 dan diberi label jelas sebagai model hibrida, bukan Boolean murni.

| Query Boolean | Arti |
| :-- | :-- |
| `admin AND gudang` | memuat kedua istilah |
| `barista OR (kitchen AND staff)` | barista, atau kitchen dan staff |
| `kurir AND motor AND NOT malam` | kurir dan motor, tetapi tidak menyebut malam |
| `"customer service" DAN onlineshop` | frasa ternormalisasi + alias Indonesia |

**Keterbatasan yang wajib dijelaskan (E.3.3)**: hasilnya ya atau tidak tanpa peringkat; satu salah ketik atau beda bentuk kata menghilangkan dokumen; tidak ada kecocokan sebagian; query kompleks sulit ditulis pengguna awam; NOT bisa membuang lowongan relevan yang hanya menyebut kata itu sekali ("tidak ada shift malam"); hasil bisa kosong atau terlalu banyak. Halaman Bandingkan Model menampilkan contoh nyata untuk tiap keterbatasan.

### 6.4 Model 2 — Vector Space Model (TF-IDF + Cosine)

**Rumus default** (dipakai di aplikasi dan fixture manual):

```
tf(t,d)    = jumlah kemunculan t di d                    (TF mentah)
idf(t)     = log10( N / df(t) )
w(t,d)     = tf(t,d) × idf(t)
w(t,q)     = tf(t,q) × idf(t)                            (IDF dari korpus)
cos(q,d)   = Σ_t w(t,q)·w(t,d)  /  ( √Σ_t w(t,q)²  ·  √Σ_t w(t,d)² )
```

**Varian untuk ablasi** (dipilih lewat `VSMConfig`):

| Komponen | Pilihan |
| :-- | :-- |
| TF | `raw` (default), `log` = 1 + log10(tf), `binary`, `aug` = 0,5 + 0,5·tf/max_tf |
| IDF | `log` = log10(N/df) (default), `smooth` = log10((N+1)/(df+1)) + 1, `none` |
| Normalisasi | `cosine` (default) |

**Aturan tepi:**

- Istilah query di luar kosakata diabaikan dan dilaporkan di `ignored_terms`.
- Istilah yang muncul di semua dokumen punya IDF 0 dan tidak menyumbang skor, dan UI menjelaskannya.
- Dokumen dengan norma 0 diberi skor 0. Query yang kosong setelah preprocessing menghasilkan `400` dengan pesan yang ramah.
- **Efisiensi**: penilaian term-at-a-time. Hanya postings milik istilah query yang dikunjungi, skor diakumulasi di dict, lalu dibagi `‖q‖·‖d‖` dengan `doc_norm` yang sudah diprakomputasi.
- **Kontribusi per istilah**: `contrib(t) = w(t,q)·w(t,d) / (‖q‖·‖d‖)`. Jumlah semua kontribusi sama persis dengan skor cosine, dan nilai ini ditampilkan sebagai stacked bar di kartu hasil.
- **Validasi**: fixture §7 dan satu query × ≥ 3 dokumen nyata dihitung tangan di laporan; selisihnya harus < 1e-6. Sebagai pembanding, scikit-learn `TfidfVectorizer(norm=None, smooth_idf=False, sublinear_tf=False)` memakai IDF `ln(N/df)+1`, sehingga yang dibandingkan adalah **urutan peringkat** (irisan Top-10 dan korelasi Spearman), bukan nilai skor. Perbedaan ini dijelaskan di laporan.

### 6.5 Model 3 — Okapi BM25

```
idf_bm25(t) = ln( 1 + (N − df(t) + 0,5) / (df(t) + 0,5) )
score(q,d)  = Σ_{t∈q} idf_bm25(t) · tf(t,d)·(k1+1) / ( tf(t,d) + k1·(1 − b + b·|d|/avgdl) )
```

- Default `k1 = 1,5`, `b = 0,75`. Grid untuk eksperimen: `k1 ∈ {0,9; 1,2; 1,5; 2,0}`, `b ∈ {0,3; 0,5; 0,75; 0,9}`.
- Istilah query yang berulang dihitung sekali per kemunculan (qtf ikut dikalikan) dan dicatat di dokumentasi.
- Kontribusi per istilah ditampilkan seperti VSM. Skor BM25 tidak ternormalisasi, jadi UI menampilkannya sebagai angka mentah dan bar relatif terhadap skor tertinggi.
- **Validasi**: fixture §7 dan pembanding urutan dengan `rank_bm25.BM25Okapi` di tes. Perbedaan rumus IDF antar library dicatat.

### 6.6 Ranking, Top-k, dan Tie-breaking

1. Hitung skor untuk semua dokumen yang memuat ≥ 1 istilah query. Dokumen berskor 0 tidak ditampilkan.
2. Urutkan menurun. Peringkat dimulai dari 1.
3. Top-k: UI menyediakan **5** dan **10** (wajib). API juga menerima **20** untuk pooling dan untuk halaman Bandingkan.
4. **Tie-breaking deterministik**, diterapkan berurutan:
   - (a) skor dibulatkan ke 6 desimal, menurun (supaya selisih kecil akibat floating point tidak dianggap bukan seri);
   - (b) jumlah istilah query **berbeda** yang cocok, menurun (dokumen yang mencakup lebih banyak aspek kebutuhan lebih diutamakan);
   - (c) `posted_at` terbaru (lowongan baru lebih mungkin masih buka);
   - (d) `doc_id` naik (penentu akhir yang stabil).
5. Dokumen yang skornya seri ditandai di UI dengan badge "seri — diputus oleh aturan (b/c/d)", supaya penguji bisa melihat aturannya bekerja. Field `tie_break` di API menyebut aturan mana yang memutuskan.
6. Filter (bidang, tipe, pendidikan, lokasi) membatasi kandidat **setelah** penilaian. IDF dan avgdl tetap dihitung dari seluruh korpus, sehingga skor sebuah dokumen tidak berubah saat filter dipakai.

### 6.7 Isi setiap hasil pencarian

Peringkat, `doc_id`, judul, perusahaan, lokasi, bidang (chip berwarna), tipe pekerjaan, pendidikan, gaji (bila ada), skor (angka + bar), istilah query yang cocok (di-highlight di potongan teks), tiga istilah dengan kontribusi terbesar, badge seri bila ada, dan potongan teks (±220 karakter di sekitar kecocokan terpadat).

Untuk query yang **persis** termasuk daftar query uji, tampil label **Relevan / Tidak relevan / Belum dinilai** dari qrels (memenuhi E.6.7). Untuk query lain, pengguna bisa menandai relevansi sendiri dalam **Mode Penilaian** (§12.4.2).

---

## 7. Contoh Perhitungan Manual (Fixture Validasi)

Korpus mini ini dipakai di tiga tempat: Bab IV laporan, unit test `tests/test_manual_calc.py`, dan tombol "Muat contoh" di halaman Hitung Manual. Semua token dianggap sudah dipreprocessing.

| Dokumen | Token |
| :-- | :-- |
| D1 | admin, gudang, shift, malam |
| D2 | staff, admin, kantor |
| D3 | kurir, gudang |

**Query**: `admin gudang`, N = 3.

**DF dan IDF** (log10):

| Term | df | idf = log10(3/df) |
| :-- | :-: | :-: |
| admin | 2 | 0,176091 |
| gudang | 2 | 0,176091 |
| shift, malam, staff, kantor, kurir | 1 | 0,477121 |

**Vektor query**: w(admin,q) = w(gudang,q) = 0,176091; ‖q‖ = √(2 × 0,176091²) = **0,249031**.

| Dokumen | Dot product q·d | ‖d‖ | Cosine |
| :-- | :-: | :-: | :-: |
| D1 | 0,062016 | 0,719240 | **0,346242** |
| D3 | 0,031008 | 0,508579 | **0,244830** |
| D2 | 0,031008 | 0,697350 | **0,178555** |

Peringkat VSM: **D1 > D3 > D2**. D3 dan D2 punya dot product yang sama, tetapi D3 lebih pendek sehingga normanya lebih kecil. Inilah efek normalisasi panjang pada cosine.

**BM25** (k1 = 1,5; b = 0,75; avgdl = 3; idf_bm25(admin) = idf_bm25(gudang) = ln(1 + 1,5/2,5) = 0,470004):

| Dokumen | Skor BM25 |
| :-- | :-: |
| D1 | **0,817398** |
| D3 | **0,552945** |
| D2 | **0,470004** |

Peringkat BM25 sama dengan VSM. Fixture tambahan untuk **tie-breaking** (dua dokumen identik isinya dengan `posted_at` berbeda) dan untuk **Boolean** (`admin AND NOT malam` → {D2}; `kurir OR staff` → {D2, D3}) juga ada di tes.

Untuk validasi pada korpus nyata, laporan memuat satu query uji (misalnya Q01) × 3 dokumen teratas yang dihitung manual di spreadsheet. Halaman Hitung Manual menampilkan angka yang sama dan menyediakan tombol **"Unduh CSV"** untuk lampiran laporan.

---

## 8. Rencana Evaluasi

### 8.1 Query uji (draf; difinalkan setelah profiling korpus di M1)

| ID | Query bebas (VSM/BM25) | Query Boolean setara | Yang diuji |
| :-- | :-- | :-- | :-- |
| Q01 | admin gudang | `admin AND gudang` | ambiguitas admin lintas bidang |
| Q02 | barista part time | `barista AND parttime` | normalisasi campur bahasa |
| Q03 | staff akuntansi pajak | `akuntansi AND pajak` | istilah spesifik keuangan |
| Q04 | kurir motor | `kurir AND motor` | logistik, istilah pendek |
| Q05 | customer service online shop | `customerservice AND onlineshop` | normalisasi frasa |
| Q06 | content creator tiktok | `contentcreator AND tiktok` | istilah Inggris dan merek |
| Q07 | sales lapangan | `sales AND lapangan` | sales vs business development |
| Q08 | perawat klinik | `perawat AND klinik` | bidang kesehatan |
| Q09 | guru bahasa inggris | `guru AND inggris` | bidang pendidikan |
| Q10 | operator produksi pabrik | `operator AND produksi` | bidang produksi |
| Q11 | magang marketing digital | `(magang OR intern) AND marketing` | OR, sinonim magang/intern |
| Q12 | kasir minimarket | `kasir AND minimarket` | ritel |
| Q13 | rekrutmen hr fresh graduate | `(rekrutmen OR recruitment) AND hr` | campur bahasa + level |
| Q14 | admin online shop tanpa gudang | `admin AND onlineshop AND NOT gudang` | operator NOT |
| Q15 | teknisi ac | `teknisi AND ac` | token pendek "ac" |

Lima query **cadangan** (tidak dievaluasi, hanya untuk latihan demo) disimpan di `data/eval/demo_queries.csv`.

### 8.2 Kriteria relevansi

Relevansi dinilai **bertingkat** (0/1/2) agar nDCG bisa dihitung. Untuk P@k, R@k, AP, MAP, dan MRR, label dipetakan ke biner dengan **relevan = nilai 2** (ketat). Hasil dengan pemetaan longgar (nilai ≥ 1) dilaporkan sebagai analisis sensitivitas.

| Nilai | Arti | Contoh untuk Q01 "admin gudang" |
| :-: | :-- | :-- |
| 2 — Relevan | peran utama lowongan (dari judul dan tanggung jawab) sesuai maksud query, dan cocok untuk pemula | "Admin Gudang", "Staff Administrasi Warehouse" |
| 1 — Sebagian | sebagian sesuai: peran bersinggungan, atau sesuai tapi bukan untuk pemula | "Staff Gudang" yang tugasnya sedikit administratif; "Kepala Admin Gudang (3 th pengalaman)" |
| 0 — Tidak relevan | istilah query muncul tapi bukan peran utama, atau perannya berbeda | "Admin Keuangan" yang alamat kantornya dekat gudang |

Kasus abu-abu diputuskan bersama, dicatat di `data/eval/judgment_notes.md`, dan dipakai konsisten di query berikutnya.

### 8.3 Prosedur pooling dan anotasi

1. **Pool per query** dibentuk oleh `scripts/make_pool.py`: gabungan Top-20 dari **setiap konfigurasi** pada §9 (VSM default, BM25 default, dan semua varian ablasi), ditambah seluruh hasil Boolean (bila > 40, ambil 40 secara acak dengan seed 42 dan catat), ditambah 5 dokumen acak dari luar pool sebagai **pemeriksaan kebocoran**.
2. Pool disimpan di `data/eval/pool/Qxx.csv` (doc_id, judul, potongan teks, kolom `label_a`, `label_b` kosong). Urutannya **diacak** dan model asalnya **disembunyikan**, supaya anotator tidak bias ke model tertentu.
3. **Dua anotator** dari anggota berbeda menilai **semua** dokumen untuk minimal 30% query (5 query), dan satu anotator untuk sisanya. Selisih dibahas, dan kesepakatan awal dilaporkan dengan **Cohen's κ**.
4. Anotasi bisa dilakukan di spreadsheet atau di **halaman anotasi lokal** `/anotasi` (P1, hanya aktif di mode development karena menulis berkas).
5. Hasil akhir: `data/eval/qrels.csv` dengan kolom `query_id, doc_id, grade, annotator_a, annotator_b, verified`.
6. Dokumen di luar pool dianggap tidak relevan. Akibatnya Recall@10 cenderung **terlalu optimistis**. Hal ini ditulis di bagian keterbatasan bersama hasil pemeriksaan 5 dokumen acak (bila ada yang relevan di luar pool, itu bukti pool belum lengkap).

Perkiraan beban: 15 query × ±45 dokumen ≈ 675 penilaian, ditambah 5 query × 45 dokumen untuk anotator kedua ≈ 225, totalnya ±900. Ukur kecepatan nyata pada 20 dokumen pertama, lalu sesuaikan ukuran pool (misalnya Top-15).

### 8.4 Label draf dari AI (transparansi)

Supaya pipeline evaluasi dan UI bisa dibangun dan diuji ujung-ke-ujung sebelum anotasi manusia selesai, implementasi boleh mengisi `qrels.csv` dengan label **draf** berkolom `annotator_a = "ai_draft"` dan `verified = false`. Aturannya:

- UI Evaluasi menampilkan banner kuning **"Qrels berisi label draf AI yang belum diverifikasi"** selama masih ada baris `verified = false`.
- `run_evaluation.py` menulis peringatan yang sama di `results/evaluation.json`.
- Angka dari label draf **tidak boleh** masuk laporan. Anggota harus menilai ulang (bukan sekadar menyetujui), lalu draf AI dipakai sebagai "anotator ketiga" untuk analisis kesepakatan bila diinginkan.
- Semua ini dicatat di `docs/ai-disclosure.md`.

### 8.5 Metrik

```
P@k      = |relevan ∩ top-k| / k
R@k      = |relevan ∩ top-k| / |relevan di pool|
AP       = (1/|R|) · Σ_{k: d_k ∈ R} P@k        (dihitung sampai top-20; |R| = semua relevan di pool)
MAP      = rata-rata AP atas semua query
RR       = 1 / peringkat dokumen relevan pertama (0 bila tidak ada di top-20)
MRR      = rata-rata RR
DCG@10   = Σ_{i=1..10} (2^{grade_i} − 1) / log2(i + 1)
nDCG@10  = DCG@10 / IDCG@10
```

- **VSM dan BM25**: P@5, P@10, R@10, AP, MAP, MRR, nDCG@10 per query dan rata-rata.
- **Boolean**: metrik berbasis himpunan, yaitu precision, recall, dan F1 atas **seluruh** hasil. P@5 dan P@10 dihitung atas k dokumen pertama menurut `doc_id` dan diberi catatan bahwa urutannya tidak bermakna. Untuk perbandingan yang adil, laporan juga menyajikan **Boolean + rerank BM25** (P1).
- **Uji signifikansi** (P1): uji peringkat bertanda Wilcoxon berpasangan untuk AP per query (VSM vs BM25), dengan catatan bahwa n = 15 kecil sehingga hasilnya indikatif.
- **Kesepakatan anotator**: Cohen's κ (biner ketat) dan κ berbobot linear (bertingkat).

### 8.6 Analisis wajib di Bab IV

- **Dokumen relevan yang ditemukan dan yang terlewat** per model, beserta penyebabnya (beda ejaan, sinonim, istilah hanya di judul, over-stemming).
- **Dokumen tidak relevan di Top-10**, beserta penyebabnya (polisemi "admin", istilah hanya di bagian benefit atau alamat, dokumen pendek berskor tinggi di cosine, dan pengaruh saturasi tf di BM25).
- **Perbandingan model per tipe query**: kapan Boolean lebih tepat (query tegas dengan NOT), kapan VSM atau BM25 unggul, dan kenapa.
- **Analisis kesalahan ranking**: untuk 3 query terburuk, telusuri kontribusi istilah dokumen yang salah peringkat menggunakan halaman Hitung Manual.
- **Rekomendasi perbaikan berbasis temuan**, bukan daftar fitur umum.

Semua angka dihasilkan `scripts/run_evaluation.py` dari `queries.csv` dan `qrels.csv`, lalu ditulis ke `data/results/`: `evaluation.json` untuk UI, `per_query.csv`, `ablation.csv`, dan `tables.md` berisi tabel Markdown siap tempel ke laporan. **Tidak ada angka yang diketik tangan di laporan.**

---

## 9. Eksperimen Tambahan (Capaian Sangat Tinggi)

Kriteria capaian "sangat tinggi" di PDF ketentuan: "perbandingan VSM dengan BM25, analisis pengaruh preprocessing, atau evaluasi MAP". Ketiganya dipenuhi.

### 9.1 Perbandingan model

| Kode | Model | Konfigurasi |
| :-- | :-- | :-- |
| M-BOOL | Boolean | query Boolean setara dari §8.1 |
| M-BOOL+R | Boolean + rerank BM25 | P1 |
| M-VSM | VSM | TF raw, IDF log10 (default) |
| M-BM25 | BM25 | k1 = 1,5; b = 0,75 |

### 9.2 Ablasi preprocessing (dengan model VSM dan BM25)

| Kode | Pembersihan | Normalisasi | Stopword | Stemming |
| :-- | :-: | :-: | :-: | :-: |
| P-FULL (baseline) | ✓ | ✓ | ✓ | ✓ |
| P-NOSTEM | ✓ | ✓ | ✓ | ✗ |
| P-NOSTOP | ✓ | ✓ | ✗ | ✓ |
| P-NONORM | ✓ | ✗ | ✓ | ✓ |
| P-MIN | ✓ | ✗ | ✗ | ✗ |

Yang dilaporkan untuk setiap konfigurasi: MAP, P@10, ukuran kosakata, rata-rata panjang dokumen, dan contoh query yang paling berubah.

### 9.3 Ablasi pembobotan VSM

| Kode | TF | IDF |
| :-- | :-- | :-- |
| W-RAW (baseline) | raw | log10(N/df) |
| W-LOG | 1 + log10(tf) | log10(N/df) |
| W-BIN | biner | log10(N/df) |
| W-SMOOTH | raw | log10((N+1)/(df+1)) + 1 |

### 9.4 Sensitivitas parameter BM25

Grid `k1 × b` (16 kombinasi) dengan MAP sebagai metrik, disajikan sebagai **heatmap** di halaman Evaluasi. Peringatan *overfitting* ke 15 query ditulis di laporan, dan parameter default tidak diganti hanya karena grid menunjukkan angka sedikit lebih tinggi.

### 9.5 Bobot judul (P1)

`text = title × 2 + skills + description` dibandingkan dengan baseline, untuk menjawab apakah judul lowongan pantas diberi bobot lebih.

Semua eksperimen dijalankan dengan satu perintah `python scripts/run_evaluation.py --all`, dengan hasil ditulis ke `data/results/` dan divisualisasikan di halaman Evaluasi.

---

## 10. Arsitektur dan Tech Stack

### 10.1 Diagram arsitektur

```mermaid
flowchart LR
  subgraph Offline["Offline (laptop anggota)"]
    HF[(Hugging Face<br/>glints-job-scraping)] --> BD[build_dataset.py]
    BD --> C[(data/processed/corpus.csv)]
    C --> BI[build_index.py]
    BI --> IDX[(data/index/default.json)]
    C --> MP[make_pool.py] --> POOL[(data/eval/pool/*.csv)]
    POOL -->|anotasi manusia| QR[(data/eval/qrels.csv)]
    IDX --> RE[run_evaluation.py]
    QR --> RE --> RES[(data/results/*.json, *.csv, tables.md)]
  end

  subgraph Vercel["Vercel (satu proyek)"]
    subgraph Edge["CDN / Static"]
      NX[Next.js App Router<br/>halaman + aset]
    end
    subgraph Fn["Python Function: api/index.py"]
      FA[FastAPI] --> IR[paket ir/<br/>preprocess · index · boolean · vsm · bm25 · ranking · metrics]
      IR --> IDX2[(data/index + data/results<br/>dibundel lewat includeFiles)]
    end
    NX -- "fetch /api/*" --> FA
  end

  User((Pengguna / Dosen)) --> NX
  IDX -. git push .-> IDX2
  RES -. git push .-> IDX2
```

### 10.2 Alur pemrosesan query

```mermaid
flowchart TD
  Q[Query pengguna + metode + k + filter] --> V{Metode?}
  V -- Boolean --> L[Lexer & parser<br/>shunting-yard] --> A1[analyze tiap operand] --> S[Operasi himpunan pada postings] --> O1[Urut doc_id, potong k]
  V -- VSM / BM25 --> A2["analyze(query)"] --> T[Ambil postings istilah query] --> SC[Akumulasi skor<br/>cosine atau BM25] --> F[Terapkan filter] --> R[Urut + tie-breaking a→d] --> O2[Top-k + kontribusi istilah + snippet]
  O1 --> J[Respons JSON]
  O2 --> J
  J --> UI[Kartu hasil + panel penjelasan]
```

### 10.3 Tech stack

| Lapisan | Pilihan | Alasan |
| :-- | :-- | :-- |
| Bahasa IR | **Python 3.12** | rekomendasi dosen (C.5); runtime Python default Vercel; PySastrawi |
| Algoritma | **Python murni** (`math`, `collections`) di paket `ir/` | setiap rumus terbaca dan bisa dijelaskan; bundle kecil |
| Stemmer | **PySastrawi** 1.2.x | stemmer bahasa Indonesia standar (MIT) |
| API | **FastAPI** + Pydantic v2 | skema tervalidasi, Swagger otomatis di `/api/docs` untuk demo |
| Runtime hosting API | **Vercel Python Function** (`api/index.py`, ASGI) | satu proyek dan satu domain dengan frontend, tanpa CORS |
| Server lokal API | Uvicorn | `uvicorn api.index:app --reload --port 8000` |
| Frontend | **Next.js** (App Router, versi stabil terbaru saat scaffold, ≥ 15) + **React 19** + **TypeScript** | integrasi Vercel kelas satu, routing per halaman, SSR untuk halaman statis |
| Styling | **Tailwind CSS v4** + CSS variables (design tokens §12.2) | konsisten, cepat, dukung dark mode |
| Komponen | Radix UI primitives (Dialog, Tabs, Tooltip, Select, Popover) | aksesibel tanpa mengunci gaya |
| Animasi | **Motion** (framer-motion) | transisi halaman, animasi token di Lab Preprocessing, angka bergerak |
| Grafik | **Recharts** (bar, radar, line) + heatmap buatan sendiri (CSS grid) | grafik evaluasi |
| Data fetching | **TanStack Query** | cache, status loading/error, dedup permintaan |
| State URL | `useSearchParams` (`?q=&m=&k=&bidang=`) | hasil bisa dibagikan saat demo |
| Ikon | lucide-react | ringan |
| Font | **Bricolage Grotesque** (display), **Plus Jakarta Sans** (teks; dirancang oleh desainer Indonesia), **JetBrains Mono** (angka dan rumus), lewat `next/font` | identitas visual (§12.2) |
| Data | CSV + JSON di repo, tanpa database | ±400 dokumen muat di memori dan mudah direproduksi |
| Tes Python | pytest, pytest-cov, httpx (TestClient); scikit-learn dan rank_bm25 **hanya** di tes | validasi silang |
| Tes frontend | `tsc --noEmit`, ESLint, Playwright smoke test (P1) | |
| CI (P1) | GitHub Actions: pytest + `next build` | menjaga `main` selalu bisa di-deploy |

### 10.4 Keputusan arsitektur dan alternatif yang ditolak

| Keputusan | Alternatif | Alasan menolak alternatif |
| :-- | :-- | :-- |
| Next.js + FastAPI di satu proyek Vercel | Streamlit | tidak bisa di-hosting di Vercel; UI kurang fleksibel |
| | React + Vite (PRD v1) | bisa, tapi Next.js memberi routing, `next/font`, optimasi gambar, dan integrasi Vercel tanpa konfigurasi tambahan |
| | Semua algoritma di TypeScript | menyimpang dari rekomendasi Python, dan stemmer Indonesia harus di-port |
| | Backend terpisah (Render/Railway) | dua deployment, CORS, dan cold start ganda |
| Indeks dibangun offline dan di-commit | Bangun indeks saat cold start | cold start lebih lama, padahal filesystem Vercel read-only kecuali `/tmp` |
| Python murni | NumPy | NumPy menambah ±30 MB bundle dan menyembunyikan operasi; kecepatan tidak dibutuhkan untuk 400 dokumen |
| Hasil evaluasi diprakomputasi | Hitung evaluasi saat request | evaluasi lengkap (semua ablasi) terlalu berat untuk satu request serverless |

---

## 11. Spesifikasi API

- Basis path `/api`, format JSON UTF-8, dan dokumentasi Swagger di `/api/docs`.
- Skema didefinisikan dengan Pydantic, dan tipe TypeScript di `lib/types.ts` ditulis agar sesuai dengan skema itu (diperiksa manual di review).
- Di Vercel, frontend dan API berada di domain yang sama, jadi tidak perlu CORS. Di lokal, Next.js mem-proxy `/api/*` ke `http://127.0.0.1:8000` lewat `rewrites` di `next.config.ts` (hanya aktif saat development).

### 11.1 Daftar endpoint

| Metode | Endpoint | Fungsi | Dipakai halaman |
| :-- | :-- | :-- | :-- |
| GET | `/api/health` | status, versi, indeks termuat, `corpus_sha256`, jumlah dokumen | semua (indikator status) |
| GET | `/api/stats` | statistik korpus dan indeks: N, kosakata, avgdl, sebaran bidang/tipe/pendidikan/lokasi, top-DF terms | Beranda, Dataset |
| GET | `/api/documents` | daftar dokumen ber-paginasi, filter bidang (`?page=&size=&bidang=`) | Dataset |
| GET | `/api/documents/{doc_id}` | isi lengkap + token hasil preprocessing + 10 istilah TF-IDF tertinggi | Detail Lowongan |
| POST | `/api/search` | pencarian Boolean, VSM, atau BM25 dengan Top-k dan filter | Cari |
| POST | `/api/compare` | menjalankan ketiga model untuk query yang sama | Bandingkan |
| POST | `/api/preprocess` | keluaran setiap tahap preprocessing untuk teks bebas atau `doc_id` | Lab Preprocessing |
| POST | `/api/explain` | rincian perhitungan VSM atau BM25 untuk 1 query × 1–5 dokumen | Hitung Manual, panel "Kenapa peringkat ini?" |
| GET | `/api/evaluation` | isi `data/results/evaluation.json` (metrik per query, rata-rata, ablasi, grid BM25, κ, flag draf) | Evaluasi |
| GET | `/api/evaluation/queries` | query uji + qrels (dengan flag `verified`) | Evaluasi, Cari |
| POST | `/api/metrics` | menghitung P@5, P@10, R@k, AP, RR, dan nDCG dari daftar peringkat dan penilaian yang dikirim | Mode Penilaian |

### 11.2 `POST /api/search`

**Permintaan**

```json
{
  "query": "admin gudang",
  "method": "vsm",
  "k": 10,
  "filters": { "bidang": ["ADM", "LOG"], "job_type": null, "education": null, "location": null }
}
```

**Respons**

```json
{
  "method": "vsm",
  "k": 10,
  "total_matches": 37,
  "took_ms": 9,
  "query_analysis": {
    "original": "admin gudang",
    "tokens": ["admin", "gudang"],
    "removed_stopwords": [],
    "stems": { "admin": "admin", "gudang": "gudang" },
    "normalization_hits": [],
    "ignored_terms": []
  },
  "boolean": null,
  "results": [
    {
      "rank": 1,
      "doc_id": "JOB-0123",
      "title": "Admin Gudang",
      "company": "…",
      "location": "Bekasi",
      "bidang": "LOG",
      "job_type": "FULL_TIME",
      "education": "HIGH_SCHOOL",
      "salary": "Rp4.500.000 – Rp5.000.000",
      "posted_at": "2026-06-10T08:00:00Z",
      "score": 0.512873,
      "tie": false,
      "tie_break": null,
      "matched_terms": ["admin", "gudang"],
      "term_contrib": [ { "term": "gudang", "value": 0.301 }, { "term": "admin", "value": 0.211 } ],
      "snippet": "… mencatat keluar masuk barang di <mark>gudang</mark> dan membuat laporan <mark>admin</mark> harian …",
      "relevance": { "grade": 2, "verified": true }
    }
  ]
}
```

**Aturan perilaku**

- `method ∈ {boolean, vsm, bm25}`; `k ∈ {5, 10, 20}`; `query` 1–300 karakter. Pelanggaran → `422`.
- Untuk Boolean: `score`, `term_contrib` = `null`; `rank` tetap diisi sebagai nomor urut tampilan; `boolean` berisi `{ "postfix": [...], "warnings": [...] }`.
- `snippet` sudah di-escape HTML, dan hanya tag `<mark>` yang dibiarkan.
- `relevance` hanya terisi bila query (setelah trim dan lowercase) sama persis dengan salah satu query uji; selain itu `null`.
- **Format kesalahan**: `{"error": {"code": "BOOLEAN_SYNTAX", "message": "Kurung tutup tanpa pasangan", "position": 14}}`. Kode yang dipakai: `EMPTY_QUERY` (400), `BOOLEAN_SYNTAX` (400), `INDEX_NOT_READY` (503), `VALIDATION` (422).

### 11.3 `POST /api/explain`

**Permintaan**: `{ "query": "admin gudang", "doc_ids": ["JOB-0123", "JOB-0045", "JOB-0300"], "model": "vsm" }` (1–5 dokumen; `model ∈ {vsm, bm25}`).

**Respons (VSM)**: `N`, `terms` (gabungan istilah query dan istilah dokumen yang relevan untuk tabel), dan untuk setiap istilah `df`, `idf`, `tf_q`, `w_q`. Untuk setiap dokumen: `tf`, `w` per istilah, `dot`, `norm_d`, `norm_q`, `cosine`, `rank`, dan **langkah perhitungan** dalam bentuk string LaTeX dan teks biasa (misalnya `"0,062016 / (0,249031 × 0,719240) = 0,346242"`). **BM25**: `k1`, `b`, `avgdl`, serta per istilah `idf_bm25`, `tf`, `|d|`, penyebut, dan kontribusi.

### 11.4 `POST /api/metrics`

**Permintaan**: `{ "ranked_doc_ids": [...], "judgments": {"JOB-0123": 2, "JOB-0045": 0}, "k_values": [5, 10] }`.
**Respons**: `{ "p_at": {"5": 0.6, "10": 0.5}, "r_at": {...}, "ap": 0.71, "rr": 1.0, "ndcg_at_10": 0.78, "judged": 10, "unjudged_in_topk": 0 }`. Fungsi yang dipakai adalah `ir/metrics.py` yang sama dengan skrip evaluasi, jadi perhitungan di demo dijamin identik dengan perhitungan di laporan.

---

## 12. Desain UI/UX

### 12.1 Arah visual: "Papan Lowongan Modern"

Konsepnya diambil dari **papan pengumuman lowongan** dan **poster loker** yang akrab di Indonesia (kertas tempel, stempel, label warna), lalu diterjemahkan menjadi antarmuka digital yang rapi. Tujuannya: hangat dan mudah didekati pencari kerja, tapi tetap terasa seperti alat analisis serius bagi dosen.

**Prinsip "tidak monoton":**

1. **Setiap halaman punya pola tata letak sendiri**: Beranda = hero + bento; Cari = daftar + panel samping; Bandingkan = tiga kolom; Lab = pipeline horizontal; Hitung Manual = lembar kerja / tabel; Evaluasi = dasbor grafik; Dataset = galeri statistik.
2. **Warna dipakai sebagai informasi**: 10 bidang punya 10 warna aksen yang konsisten di chip, garis tepi kartu, dan grafik, sehingga warna selalu membawa makna, bukan dekorasi.
3. **Gerak yang menjelaskan**: animasi dipakai untuk memperlihatkan proses (token tercoret saat jadi stopword, berubah bentuk saat di-stem, bar skor tumbuh sesuai nilai), bukan sekadar hiasan.
4. **Ritme tipografi**: judul display yang besar dan berkarakter dipadukan dengan teks tubuh yang tenang dan angka monospace.
5. **Kertas tempel**: kartu demo di Beranda bergaya "kertas tempel" dengan paku dan rotasi mikro (−0,6°). Halaman analisis tetap lurus dan rapi.

> **Revisi saat implementasi (M5):** latar krem `#F7F3EA` pada draf awal diganti dinding papan yang dingin `#EEF1F6`, karena latar krem + aksen oranye adalah pola visual paling umum pada halaman generik sehingga tidak khas. Identitas visual dipusatkan pada satu elemen: **stabilo kuning** untuk kata yang cocok (meniru kebiasaan menandai iklan loker di koran), termasuk di hero Beranda yang menjadi demo langsung (lowongan teratas berubah saat pengguna mengetik).

### 12.2 Design tokens

**Warna (mode terang / gelap)**

| Token | Terang | Gelap | Pemakaian |
| :-- | :-- | :-- | :-- |
| `--bg` | `#EEF1F6` (dinding papan, dingin) | `#10131F` | latar |
| `--surface` | `#FFFFFF` (kertas) | `#181C2B` | kartu |
| `--ink` | `#161A33` (tinta navy) | `#E8EAF2` | teks utama |
| `--ink-muted` | `#565D74` | `#A3A9BE` | teks sekunder |
| `--line` | `#D9DEE8` | `#2C3246` | garis |
| `--primary` | `#2F3BD8` (biru tinta pulpen) | `#8B94FF` | tombol utama, tautan, fokus |
| `--stamp` | `#E8452C` (merah stempel) | `#FF6A52` | **hanya** badge peringkat #1 dan paku tempel |
| `--marker` | `#FFE45C` (stabilo) | `#FFE45C` (teks tetap gelap) | highlight istilah cocok; elemen paling khas |
| `--success` / `--danger` / `--warning` | `#12805C` / `#C8322B` / `#9A6A00` | versi terang | label relevan / tidak / draf |

**Warna bidang** (dipakai sebagai `--bidang-{kode}`, dengan kontras teks diuji ≥ 4,5:1): ADM `#3D5AFE`, SLS `#FF7A00`, MKT `#E5397A`, FIN `#0E9F6E`, CSR `#00A3C4`, FNB `#B9561B`, LOG `#6D4AFF`, PRD `#5E6B7A`, KES `#E0475B`, EDU `#C29B00`.

**Tipografi**

| Peran | Font | Ukuran (clamp) |
| :-- | :-- | :-- |
| Display (H1 hero) | Bricolage Grotesque 700, tracking -0,02em | 40–72 px |
| Judul (H2/H3) | Bricolage Grotesque 600 | 24–36 / 18–22 px |
| Teks | Plus Jakarta Sans 400/500 | 15–17 px, line-height 1,6 |
| Angka, rumus, token | JetBrains Mono 500 | 13–15 px, `font-variant-numeric: tabular-nums` |

**Bentuk dan ruang**: radius 6 / 12 / 20 px; spacing berbasis 4 px; bayangan bergaya "kertas" (`0 1px 0 var(--line), 0 8px 24px -12px rgb(28 27 41 / .18)`); border 1 px; fokus ring 3 px `--primary` dengan offset 2 px.

**Motion**: durasi 150 / 250 / 400 ms; easing `cubic-bezier(.2,.8,.2,1)`; daftar hasil muncul bertahap (*stagger*, jeda 40 ms per kartu); semuanya dinonaktifkan atau dikurangi saat `prefers-reduced-motion`.

### 12.3 Peta halaman dan navigasi

| Rute | Halaman | Pola tata letak | Memenuhi |
| :-- | :-- | :-- | :-- |
| `/` | Beranda | hero dengan pencarian besar + bento statistik + "cara kerja" 3 langkah | E.6.1–2, kesan pertama demo |
| `/cari` | Cari | kolom kiri filter, tengah hasil, kanan panel penjelasan (drawer di mobile) | E.4, E.6 seluruhnya |
| `/lowongan/[id]` | Detail Lowongan | artikel + sidebar istilah TF-IDF teratas | E.6.7 |
| `/bandingkan` | Bandingkan Model | tiga kolom berdampingan + diagram Venn irisan hasil | E.3.3, E.5.6 |
| `/lab` | Lab Preprocessing | pipeline horizontal 6 tahap dengan token sebagai chip | E.2 |
| `/hitung` | Hitung Manual | lembar kerja: tabel TF, DF, IDF, bobot, dot, norma, cosine; tab BM25 | E.3 (validasi manual) |
| `/evaluasi` | Evaluasi | dasbor: kartu metrik, grafik batang per query, radar model, heatmap BM25, tabel ablasi, analisis kesalahan | E.5 |
| `/dataset` | Dataset | galeri statistik + contoh sebelum/sesudah + penjelajah dokumen | E.1 |
| `/tentang` | Tentang | tim dan kontribusi, metodologi singkat, pengungkapan AI, referensi | H.2, F.3.7 |
| `/anotasi` | Anotasi (dev only) | satu dokumen per layar, tombol 0/1/2 dan pintasan keyboard | §8.3 |

**Navigasi**: header lengket berisi logo "TemuKerja", tautan halaman, tombol tema (terang/gelap), dan indikator status API (titik hijau/kuning/merah dari `/api/health`). Di mobile, navigasi bawah menampilkan 5 ikon (Cari, Bandingkan, Lab, Hitung, Evaluasi) dan sisanya masuk menu.

### 12.4 Spesifikasi per halaman

#### 12.4.1 Beranda `/`

```
┌──────────────────────────────────────────────────────────────────────────┐
│ TemuKerja      Cari  Bandingkan  Lab  Hitung  Evaluasi  Dataset   ◐  ● API│
├──────────────────────────────────────────────────────────────────────────┤
│   Temukan kerja pertamamu,                         ┌──────────┐          │
│   bukan sekadar kata kunci.                        │ ADMIN    │ (kartu   │
│                                                    │ GUDANG   │ tempel   │
│  ┌────────────────────────────────────────┐ [Cari] │ #1 0,51  │ beranimasi│
│  │ coba: "barista part time" ▌            │        └──────────┘ melayang)│
│  └────────────────────────────────────────┘                              │
│  Metode: [VSM]  BM25  Boolean      Top: [5] 10                           │
│  Contoh: (admin gudang) (kurir AND motor) (content creator tiktok)       │
├──────────────────────────────────────────────────────────────────────────┤
│ ┌─ 400 lowongan ─┐ ┌─ 10 bidang (chip warna) ─────┐ ┌─ 5.2k istilah ─┐    │
│ │ angka animasi  │ │ ▇▇▅▅▅▄▄▃▃▂ sebaran bidang    │ │ avgdl 118      │    │
│ └────────────────┘ └──────────────────────────────┘ └────────────────┘    │
│ ┌─ Cara kerja: 1 Preprocessing → 2 Pembobotan → 3 Ranking (ilustrasi) ─┐  │
│ └───────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────┘
```

- Placeholder kolom pencarian berganti otomatis (efek mengetik) di antara contoh query.
- Chip contoh langsung mengisi query dan metode yang sesuai.
- Bento statistik diambil dari `/api/stats`, dan angkanya beranimasi naik saat masuk viewport.

#### 12.4.2 Cari `/cari`

```
┌ Filter ──────────┐┌ Hasil ───────────────────────────────────┐┌ Kenapa? ────────┐
│ Bidang           ││ [ admin gudang                 ] [Cari]  ││ #1 JOB-0123     │
│ ☑ ADM ☑ LOG …    ││ VSM · BM25 · Boolean   Top 5 · 10        ││ cos = 0,5129    │
│ Tipe             ││ 37 cocok · 9 ms · query → admin, gudang  ││ ▇▇▇▇ gudang .301│
│ ○ Semua ○ Magang ││ ⓘ "yang" diabaikan (stopword)            ││ ▇▇▇ admin  .211 │
│ Pendidikan       ││ ┌──────────────────────────────────────┐ ││ [Lihat hitungan │
│ Lokasi [Bekasi ▾]││ │▌#1  Admin Gudang      LOG  ⓢ Relevan │ ││  lengkap →]     │
│                  ││ │▌PT … · Bekasi · Full time · SMA      │ ││                 │
│ [Mode Penilaian] ││ │▌▇▇▇▇▇▇▇▇░░ 0,5129  gudang·admin      │ ││ Mode Penilaian: │
│                  ││ │▌…catat barang di «gudang»…           │ ││ P@5  0,60       │
│                  ││ └──────────────────────────────────────┘ ││ P@10 0,50       │
│                  ││ #2 … (seri dengan #3 — diputus aturan c) ││ AP   0,71       │
└──────────────────┘└──────────────────────────────────────────┘└─────────────────┘
```

- **Kartu hasil**: garis tepi kiri berwarna bidang, nomor peringkat besar (dengan badge oranye "stempel" untuk #1), judul, metadata, bar skor beranimasi, chip istilah cocok, potongan teks dengan `<mark>`, dan label relevansi bila ada. Mengklik kartu membuka panel "Kenapa?"; tombol "Detail" membuka `/lowongan/[id]`.
- **Mode Boolean**: kolom query menampilkan pewarnaan sintaks (operator ditampilkan sebagai chip postfix berwarna `--primary`) dan bantuan sintaks yang bisa diklik. Kolom skor diganti label "tidak diperingkat". Kesalahan sintaks ditandai dengan garis bergelombang merah di posisi yang salah.
- **Mode Penilaian** (US11): setiap kartu mendapat tombol ✓ Relevan / ✗ Tidak. Panel kanan menghitung P@5, P@10, AP, dan nDCG secara langsung lewat `/api/metrics`, dilengkapi rumus dan angka yang dimasukkan, misalnya "P@5 = 3/5 = 0,60". Penilaian disimpan di `sessionStorage` per query.
- **Keadaan wajib**: skeleton loading (kartu bergaris berkedip); hasil kosong (ilustrasi + saran: "coba VSM untuk kecocokan sebagian", "hapus NOT"); kesalahan sintaks; API tidak aktif (banner dengan tombol coba lagi); cold start (pesan "Membangunkan server…" bila > 1,5 detik).
- **URL**: `/cari?q=admin+gudang&m=vsm&k=10&bidang=ADM,LOG`.
- **Keyboard**: `/` fokus ke kolom pencarian, `Enter` cari, `j`/`k` pindah kartu, `r`/`x` tandai relevan/tidak di Mode Penilaian.

#### 12.4.3 Bandingkan Model `/bandingkan`

Tiga kolom (Boolean | VSM | BM25) untuk query yang sama dengan Top-10. Kartu ringkas yang sama di kolom berbeda dihubungkan dengan warna sorot saat di-hover. Di atasnya ada **diagram Venn** (SVG) yang menunjukkan irisan dan selisih hasil, serta **korelasi peringkat** (Kendall τ) antara VSM dan BM25. Bagian bawah memuat kartu "Keterbatasan Boolean yang terlihat di query ini" yang dibuat otomatis, misalnya "12 dokumen VSM tidak muncul di Boolean karena hanya memuat 1 dari 2 istilah". Untuk query Boolean, tersedia toggle "query Boolean setara" yang mengubah query bebas menjadi AND otomatis.

#### 12.4.4 Lab Preprocessing `/lab`

- Input: tempel teks bebas, pilih dokumen acak dari korpus, atau pilih contoh.
- **Pipeline horizontal** 6 kartu tahap (Pembersihan → Case folding → Normalisasi → Tokenisasi → Stopword → Stemming), dengan panah beranimasi di antaranya. Di mobile tata letaknya vertikal.
- Token ditampilkan sebagai chip monospace. Di tahap Stopword, token yang dibuang **tercoret dan memudar**. Di tahap Stemming, chip **berubah bentuk** (animasi *morph* dari "pelayanan" ke "layan"). Normalisasi menampilkan aturan kamus yang terpakai sebagai tooltip.
- Toggle per tahap (nyala/mati) untuk melihat pengaruhnya, dengan penghitung jumlah token dan kosakata unik di setiap tahap.
- Panel "Pengaruh pada retrieval" berisi penjelasan singkat per tahap (sesuai E.2: "menjelaskan pengaruhnya terhadap retrieval").

#### 12.4.5 Hitung Manual `/hitung`

- Input: query + pilih 1–5 dokumen (dari hasil pencarian terakhir, cari berdasarkan ID, atau tombol **"Muat contoh mini (D1–D3)"** dari §7).
- **Tab VSM**: (1) tabel DF/IDF; (2) tabel TF dan bobot w = tf×idf per dokumen (sel yang nilainya nol dibuat redup); (3) vektor query; (4) dot product per dokumen sebagai penjumlahan suku yang terlihat; (5) norma; (6) cosine dan peringkat. Setiap langkah bisa diperluas untuk melihat rumus LaTeX (dirender dengan KaTeX) dan angka yang disubstitusikan.
- **Tab BM25**: tabel idf_bm25, komponen panjang |d|/avgdl, penyebut, dan kontribusi per istilah, dengan slider k1 dan b yang langsung memperbarui hasil.
- Tombol **Unduh CSV** dan **Salin sebagai tabel Markdown** untuk laporan.
- Badge validasi: "Cocok dengan skor mesin pencari ✓ (selisih 0,000000)", yaitu perbandingan nilai `/api/explain` dengan `/api/search`.

#### 12.4.6 Evaluasi `/evaluasi`

- Banner draf AI bila qrels belum diverifikasi (§8.4).
- **Kartu metrik utama**: MAP, P@5, P@10, R@10, MRR, nDCG@10 per model, dengan angka besar monospace dan delta terhadap model lain.
- **Grafik batang berkelompok** P@10 per query (Q01–Q15) × model; klik batang membuka rincian query.
- **Radar chart** profil model (enam metrik).
- **Tabel ablasi** preprocessing dan pembobotan dengan sel berwarna (hijau lebih baik dari baseline, merah lebih buruk).
- **Heatmap** grid BM25 k1 × b dengan nilai MAP.
- **Rincian per query** (accordion): Top-10 setiap model dengan label relevansi, daftar relevan yang terlewat, daftar tidak relevan yang masuk, dan catatan analisis dari `data/eval/analysis_notes.md`.
- **Kesepakatan anotator**: κ dan matriks kebingungan 2×2.
- Bagian "Keterbatasan evaluasi" (pool tidak lengkap, n query kecil, subjektivitas) ditampilkan tetap, bukan disembunyikan.

#### 12.4.7 Dataset `/dataset`

Galeri statistik dalam pola bento: jumlah per tahap pipeline (75.748 → 40.539 → … → 400) sebagai **diagram corong**; sebaran bidang, tipe, dan pendidikan; histogram panjang dokumen; 20 istilah dengan DF tertinggi; contoh dokumen **sebelum vs sesudah** preprocessing (diff berdampingan); kartu sumber dan lisensi; serta tabel penjelajah dokumen dengan paginasi dan filter bidang.

#### 12.4.8 Tentang `/tentang`

Kartu anggota (nama, NIM, peran, modul yang dipegang), timeline pengerjaan dari riwayat commit (diekspor ke `public/data/commits.json` oleh skrip), ringkasan metodologi, **pengungkapan penggunaan AI dan library** (isi dari `docs/ai-disclosure.md`), dan daftar referensi.

### 12.5 Responsif dan aksesibilitas

- Breakpoint 360 / 640 / 1024 / 1280 px. Tiga kolom di Cari menjadi satu kolom dengan drawer di bawah 1024 px. Bandingkan menjadi tab di bawah 768 px.
- Target WCAG 2.2 AA: kontras ≥ 4,5:1, semua kontrol bisa dioperasikan dengan keyboard, fokus terlihat, `aria-live="polite"` untuk jumlah hasil, label pada semua input, grafik disertai tabel data alternatif (tombol "lihat sebagai tabel"), dan warna bidang selalu disertai teks kode bidang (tidak mengandalkan warna saja).
- Bahasa antarmuka: Indonesia. Istilah teknis (TF-IDF, cosine, BM25, Precision@k) tetap dalam bentuk aslinya, dengan tooltip penjelasan.

### 12.6 Konten dan copywriting

Nada bicaranya ramah tapi lugas, menyapa pengguna dengan "kamu" di bagian pengguna dan bahasa netral di halaman analisis. Pesan kesalahan selalu menjelaskan apa yang terjadi dan apa yang bisa dilakukan, misalnya: *"Kurung tutup di posisi 14 tidak punya pasangan. Hapus atau tambahkan kurung buka."*

---

## 13. Non-Functional Requirements

| Aspek | Persyaratan |
| :-- | :-- |
| Performa API | p95 `/api/search` < 300 ms (panas); muat indeks saat cold start < 1,5 detik; ukuran indeks ≤ 5 MB |
| Performa frontend | LCP < 2,5 detik, CLS < 0,1, JS halaman awal < 200 KB gzip; Recharts dan KaTeX dimuat secara *lazy* hanya di halaman yang membutuhkan |
| Ketersediaan | bergantung pada Vercel Hobby; cold start ditangani dengan pesan UI dan ping `/api/health` saat Beranda dimuat (*warm-up*) |
| Keamanan | input divalidasi (panjang, tipe); snippet di-escape; tidak ada eksekusi kode dari input; tanpa rahasia atau env var; header keamanan dasar (`X-Content-Type-Options`, `Referrer-Policy`) di `next.config.ts` |
| Privasi | tidak ada pelacakan pengguna; kontak di teks lowongan sudah dianonimkan (§4.4 langkah 8); penilaian di Mode Penilaian hanya disimpan di browser |
| Reproduksibilitas | seed 42 di semua langkah acak; `SOURCE.json` dengan SHA-256; versi dependensi di-pin (`requirements*.txt`, `package-lock.json`); `.python-version` = 3.12 |
| Keterpeliharaan | type hints di seluruh `ir/`; docstring dengan rumus; ruff + black (Python) dan ESLint + Prettier (TS) |
| Portabilitas | jalan di Windows, macOS, dan Linux; skrip memakai `pathlib` |
| Determinisme | hasil pencarian identik untuk input yang sama di lokal dan Vercel (diuji dengan snapshot test) |

---

## 14. Struktur Repo

```
temukerja/
├─ app/                          # Next.js App Router
│  ├─ layout.tsx                 # font, tema, header, footer
│  ├─ page.tsx                   # Beranda
│  ├─ cari/page.tsx
│  ├─ lowongan/[id]/page.tsx
│  ├─ bandingkan/page.tsx
│  ├─ lab/page.tsx
│  ├─ hitung/page.tsx
│  ├─ evaluasi/page.tsx
│  ├─ dataset/page.tsx
│  ├─ tentang/page.tsx
│  ├─ anotasi/page.tsx           # hanya development
│  └─ globals.css                # design tokens
├─ components/                   # ui/ (primitif), search/, lab/, calc/, eval/, charts/
├─ lib/                          # api.ts (klien), types.ts, bidang.ts (warna), format.ts
├─ public/                       # ikon, og-image, data/commits.json
├─ api/
│  └─ index.py                   # FastAPI app (entry Vercel Python Function)
├─ ir/                           # paket Python inti — ditulis sendiri
│  ├─ __init__.py
│  ├─ config.py                  # path, seed, PreprocessOptions, VSMConfig, BM25Config
│  ├─ text.py                    # pembersihan, normalisasi, tokenisasi
│  ├─ stopwords.py
│  ├─ stemmer.py                 # pembungkus PySastrawi + cache + pengecualian
│  ├─ preprocess.py              # analyze() → Analysis (keluaran per tahap)
│  ├─ index.py                   # InvertedIndex: build, save, load
│  ├─ boolean.py                 # lexer, shunting-yard, evaluator
│  ├─ vsm.py                     # TF/IDF varian, bobot, cosine, explain
│  ├─ bm25.py                    # BM25, explain
│  ├─ ranking.py                 # sort + tie-breaking + top-k + snippet
│  ├─ metrics.py                 # P@k, R@k, AP, RR, nDCG, kappa
│  ├─ search.py                  # fasad: search(), compare()
│  └─ schemas.py                 # model Pydantic
├─ scripts/
│  ├─ build_dataset.py
│  ├─ build_index.py
│  ├─ make_pool.py
│  ├─ run_evaluation.py          # --all untuk semua eksperimen
│  └─ export_commits.py          # untuk halaman Tentang
├─ data/
│  ├─ raw/SOURCE.json            # (CSV mentah diabaikan git)
│  ├─ processed/                 # corpus.csv, profile.json, build_log.json, samples_before_after.json
│  ├─ resources/                 # stopwords_id.txt, stopwords_en.txt, stopwords_domain.txt,
│  │                             # normalization.csv, stem_exceptions.txt, bidang_map.json
│  ├─ index/default.json
│  ├─ eval/                      # queries.csv, demo_queries.csv, qrels.csv, pool/, judgment_notes.md, analysis_notes.md
│  └─ results/                   # evaluation.json, per_query.csv, ablation.csv, bm25_grid.csv, tables.md
├─ tests/                        # pytest (lihat §16)
├─ docs/
│  ├─ PRD.md                     # dokumen ini
│  ├─ architecture.md            # diagram Mermaid untuk Bab III
│  ├─ manual-calculation.md      # contoh hitung manual untuk Bab IV
│  ├─ preprocessing-decisions.md
│  ├─ evaluation-report.md       # draf narasi Bab IV dari hasil
│  └─ ai-disclosure.md
├─ .github/workflows/ci.yml      # P1
├─ requirements.txt              # runtime Vercel: fastapi, pydantic, PySastrawi
├─ requirements-dev.txt          # + uvicorn, pytest, pytest-cov, httpx, datasets, scikit-learn, rank_bm25, ruff
├─ package.json / package-lock.json
├─ next.config.ts / tsconfig.json / eslint.config.mjs / postcss.config.mjs
├─ vercel.json / .vercelignore / .python-version
├─ .gitignore / .gitattributes / .editorconfig
└─ README.md
```

---

## 15. Deployment ke Vercel

Vercel adalah target deployment utama PRD. Sebagai alternatif untuk demo gratis,
repository juga menyediakan `render.yaml` untuk menjalankan frontend Next.js dan API
FastAPI sebagai dua web service Render terpisah. Pada Render, `API_HOST` mengatur rewrite
same-origin `/api/*` dari frontend ke API; layanan gratis dapat sleep setelah idle dan
request pertama berikutnya bisa tertunda.

### 15.1 Konfigurasi

**`vercel.json`**

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "framework": "nextjs",
  "regions": ["sin1"],
  "functions": {
    "api/index.py": {
      "maxDuration": 10,
      "includeFiles": "{ir/**,data/index/**,data/results/**,data/resources/**,data/eval/queries.csv,data/eval/qrels.csv,data/processed/corpus.csv,data/processed/profile.json,data/processed/build_log.json,data/processed/samples_before_after.json}"
    }
  },
  "rewrites": [{ "source": "/api/(.*)", "destination": "/api/index" }]
}
```

- `regions: ["sin1"]` (Singapura) dipilih karena paling dekat dengan pengguna di Indonesia.
- Aplikasi FastAPI mendaftarkan rute dengan prefiks `/api/...`, sehingga path asli tetap terbaca setelah rewrite. Hal ini diverifikasi di M6.
- **Jangan** membuat `app/api/*` (Route Handlers Next.js), supaya tidak bentrok dengan fungsi Python di `api/`.

**`requirements.txt`** (runtime saja, supaya bundle kecil): `fastapi`, `pydantic`, `PySastrawi`, dan `uvicorn` untuk server Render. Versi di-pin.

**`.python-version`**: `3.12`.

**`.vercelignore`**: `data/raw/`, `data/eval/pool/`, `tests/`, `docs/`, `scripts/`, `.github/`, `*.ipynb`.

**`next.config.ts`**: `rewrites()` mengarahkan `/api/:path*` ke `http://127.0.0.1:8000/api/:path*` saat development. Untuk Render, `API_HOST` mengaktifkan rewrite ke hostname HTTPS API; pada Vercel, routing `/api/*` ditangani `vercel.json`. Header keamanan ditambahkan di konfigurasi Next.js.

### 15.2 Langkah deploy

1. Push repo ke GitHub (repo privat atau publik sesuai keputusan kelompok).
2. Di Vercel: **Add New Project → Import** repo. Framework terdeteksi sebagai Next.js. Tidak perlu env var.
3. Deploy. Vercel membangun Next.js dan membundel `api/index.py` beserta `requirements.txt` dan `includeFiles`.
4. Verifikasi pasca-deploy (checklist M6): `GET /api/health` mengembalikan `ok` dengan `docs = 400`; pencarian Q01 dengan tiga metode; `/hitung` dengan contoh mini menampilkan 0,346242; `/evaluasi` termuat; Lighthouse sesuai target.
5. Setiap push ke `main` memicu deploy produksi, dan setiap branch atau PR mendapat Preview URL.
6. Alternatif lewat CLI: `npm i -g vercel` → `vercel` (preview) → `vercel --prod`.

### 15.3 Batasan dan mitigasi

| Batasan Vercel | Dampak | Mitigasi |
| :-- | :-- | :-- |
| Filesystem read-only (kecuali `/tmp`) | tidak bisa menulis qrels atau membangun indeks di produksi | indeks dan hasil evaluasi di-commit; halaman `/anotasi` dinonaktifkan di produksi |
| Cold start fungsi Python | permintaan pertama lambat (1–3 detik) | indeks dimuat sekali per instance (variabel modul); warm-up dari Beranda; pesan UI saat lambat |
| `maxDuration` (Hobby) | permintaan berat bisa timeout | semua endpoint < 1 detik; evaluasi diprakomputasi |
| Ukuran bundle fungsi | dependensi besar memperlambat cold start | tanpa NumPy, pandas, atau scikit-learn di runtime |
| Versi Python runtime | perbedaan perilaku dengan lokal | lokal memakai Python 3.12 (direkomendasikan `py -3.12` atau `uv`); CI memakai 3.12 |

### 15.4 Menjalankan lokal (target README)

```bash
# 1. Python (3.12)
py -3.12 -m venv .venv && .venv\Scripts\activate          # macOS/Linux: python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
# 2. (opsional) bentuk ulang data, indeks, dan evaluasi — hasilnya sudah ada di repo
python scripts/build_dataset.py && python scripts/build_index.py && python scripts/run_evaluation.py --all
# 3. Node
npm install
# 4. Jalankan keduanya sekaligus (concurrently: uvicorn :8000 + next dev :3000)
npm run dev
```

### 15.5 Alternatif Render

`render.yaml` mendefinisikan layanan web `temukerja-api` (Python/FastAPI) dan
`temu-kerja` (Node/Next.js), keduanya pada plan Free dan region Singapore. Blueprint
mengisi `API_HOST` frontend dari `RENDER_EXTERNAL_HOSTNAME` layanan API. Render menidurkan
layanan gratis setelah 15 menit tanpa trafik; request awal setelah idle dapat menunggu
sekitar satu menit. Batas 750 jam instance gratis per workspace dibagi oleh semua layanan.

---

## 16. Strategi Pengujian

| Lapisan | Berkas | Yang diuji |
| :-- | :-- | :-- |
| Preprocessing | `tests/test_text.py`, `test_preprocess.py` | pembersihan `U+FFFD`, URL, telepon; setiap aturan normalisasi; tokenisasi alfanumerik; stopword; stemming plus pengecualian; dokumen dan query lewat jalur yang sama |
| Indeks | `test_index.py` | tf, df, doc_len, avgdl pada korpus mini; simpan → muat menghasilkan objek identik; penolakan saat `corpus_sha256` tidak cocok |
| Boolean | `test_boolean.py` | prioritas NOT > AND > OR; AND implisit; kurung bersarang; alias DAN/ATAU/BUKAN; NOT di awal; operand stopword dihapus; kesalahan sintaks beserta posisinya; fixture §7 |
| VSM | `test_vsm.py`, `test_manual_calc.py` | angka fixture §7 hingga 1e-6; jumlah kontribusi = skor; varian TF/IDF; istilah OOV; IDF 0 |
| BM25 | `test_bm25.py` | angka fixture §7; batas b = 0 dan b = 1; urutan dibandingkan dengan `rank_bm25` |
| Ranking | `test_ranking.py` | tie-breaking a→d dengan fixture khusus; Top-k; filter tidak mengubah skor |
| Metrik | `test_metrics.py` | P@k, R@k, AP, RR, nDCG, dan κ dihitung tangan pada contoh kecil (termasuk kasus 0 relevan) |
| Pembanding | `test_crosscheck.py` | irisan Top-10 VSM vs scikit-learn ≥ 0,8 dan Spearman ≥ 0,9 pada 15 query; BM25 vs `rank_bm25` |
| API | `test_api.py` | semua endpoint (TestClient): status code, skema, format error, `k` invalid, query kosong |
| Snapshot | `test_snapshot.py` | Top-10 untuk 15 query × 3 metode disimpan; perubahan harus disengaja |
| Frontend | `npm run lint`, `npm run typecheck`, `npm run build` | wajib lulus sebelum commit fitur UI |
| E2E (P1) | `e2e/smoke.spec.ts` (Playwright) | cari → hasil muncul; ganti metode; Boolean dengan error sintaks; Hitung Manual dengan contoh mini menampilkan 0,346242 |

**Definition of Done** untuk setiap fitur: tes relevan lulus, lint/typecheck lulus, keadaan loading/kosong/error ditangani, tampilan dicek di 360 px dan 1280 px, dan commit mengikuti §17.

---

## 17. Alur Kerja Git dan Conventional Commits

### 17.1 Branch

- `main` selalu bisa di-deploy, dan setiap push ke `main` memicu deploy produksi di Vercel.
- Pekerjaan dilakukan di branch fitur: `feat/boolean-parser`, `fix/tie-breaking`, `docs/laporan-bab4`. Merge ke `main` lewat Pull Request yang **ditinjau minimal satu anggota lain** (bukti C.8). Saat implementasi awal oleh satu orang atau AI, commit langsung ke `main` diperbolehkan, tetap dengan format commit yang benar.

### 17.2 Format pesan commit ([Conventional Commits 1.0.0](https://www.conventionalcommits.org/))

```
<type>(<scope>): <deskripsi singkat, imperatif, huruf kecil, tanpa titik>

[badan opsional: apa dan kenapa]

[footer opsional: BREAKING CHANGE: …, Refs: #12, Co-Authored-By: …]
```

| Type | Kapan |
| :-- | :-- |
| `feat` | fitur baru (pengguna atau API) |
| `fix` | perbaikan bug |
| `docs` | dokumentasi saja (PRD, README, laporan) |
| `style` | format, tanpa mengubah logika |
| `refactor` | perubahan struktur tanpa mengubah perilaku |
| `perf` | peningkatan performa |
| `test` | menambah atau memperbaiki tes |
| `build` | dependensi, konfigurasi build |
| `ci` | GitHub Actions |
| `chore` | pekerjaan rutin lain (gitignore, skrip kecil) |
| `data` *(ekstensi proyek)* | perubahan korpus, qrels, atau berkas sumber daya; dibolehkan karena Conventional Commits mengizinkan type tambahan |

**Scope**: `dataset`, `preprocess`, `index`, `boolean`, `vsm`, `bm25`, `ranking`, `metrics`, `eval`, `api`, `ui`, `search`, `lab`, `calc`, `compare`, `dataset-page`, `deploy`, `prd`, `readme`.

**Contoh**

```
feat(boolean): add shunting-yard parser with NOT/AND/OR precedence
fix(ranking): round scores to 6 decimals before tie-breaking
test(vsm): validate cosine against manual fixture to 1e-6
data(eval): add verified qrels for Q01-Q05 (annotators A, B)
build(deploy): add vercel.json with python function includeFiles
docs(prd): update PRD for vercel hosting and entry-level case study
```

### 17.3 Aturan tambahan

- Satu commit = satu perubahan logis, dan setiap commit sebaiknya tetap lulus tes.
- Jangan commit `data/raw/*.csv`, `.env*`, `node_modules`, `.venv`, atau `.vercel`.
- Commit yang dibantu AI memakai footer `Co-Authored-By` yang jujur (sejalan dengan H.2).
- Tag rilis: `v1.0.0` saat siap presentasi; `CHANGELOG.md` bisa dibangkitkan dari riwayat commit (P2).

---

## 18. Milestone Implementasi

Urutan ini dipakai saat implementasi. Setiap milestone diakhiri dengan tes yang lulus dan commit-commit konvensional.

| M | Nama | Keluaran | Contoh commit | Gerbang |
| :-- | :-- | :-- | :-- | :-- |
| M0 | Scaffold | Next.js + Tailwind + struktur `ir/`, `api/`, `scripts/`, `tests/`; tooling (ruff, ESLint, Prettier); `npm run dev` menjalankan dua server | `build: scaffold next.js app with tailwind`, `build(api): add fastapi entry and python tooling` | `npm run build` dan `pytest` (kosong) lulus |
| M1 | Dataset | `build_dataset.py`, `bidang_map.json`, `corpus.csv` (±400), `profile.json`, `SOURCE.json`, contoh sebelum/sesudah | `feat(dataset): build stratified entry-level corpus from glints` | ≥ 300 dokumen, 10 bidang terisi, angka build_log tercatat |
| M2 | Preprocessing | `text.py`, `stopwords.py`, `stemmer.py`, `preprocess.py`, berkas sumber daya, tes | `feat(preprocess): add normalization dictionary for entry-level jobs` | tes preprocessing lulus |
| M3 | Indeks + model | `index.py`, `boolean.py`, `vsm.py`, `bm25.py`, `ranking.py`, `build_index.py`, tes fixture §7 dan pembanding | `feat(vsm): implement tf-idf weighting and cosine scoring` | fixture cocok hingga 1e-6; pembanding lulus |
| M4 | API | `api/index.py` + `ir/search.py` + `schemas.py`, semua endpoint §11, tes API | `feat(api): add search, explain, and metrics endpoints` | `test_api.py` lulus; Swagger tampil |
| M5 | UI inti | design tokens, layout, Beranda, Cari (termasuk Mode Penilaian), Detail | `feat(ui): add search page with score bars and explain panel` | semua butir E.6 terpenuhi di UI |
| M6 | UI analisis | Lab, Hitung Manual, Bandingkan, Dataset, Tentang | `feat(calc): add step-by-step tf-idf worksheet` | — |
| M7 | Evaluasi | `metrics.py`, `make_pool.py`, query uji, qrels draf AI, `run_evaluation.py --all`, halaman Evaluasi | `feat(eval): add pooled evaluation with ablation and bm25 grid` | `evaluation.json` lengkap; banner draf tampil |
| M8 | Siap deploy | `vercel.json`, `.vercelignore`, `.python-version`, header keamanan, README lengkap, `ai-disclosure.md`, dokumen pendukung laporan, CI | `build(deploy): configure vercel python function and rewrites` | `next build` lulus; checklist §15.2 lulus di preview |
| M9 | Anotasi manusia *(kelompok)* | qrels terverifikasi, κ, analisis | `data(eval): replace ai drafts with verified judgments` | banner draf hilang; angka siap masuk laporan |

---

## 19. Pemetaan Rubrik dan Checklist Ketentuan UAS

| Komponen rubrik | Bobot | Bukti di proyek |
| :-- | :-- | :-- |
| Analisis masalah, tema, kualitas dataset | 10% | §1, §3, §4; halaman Dataset (corong pipeline, profiling); `SOURCE.json`; Bab I & III |
| Text preprocessing | 15% | §6.1; Lab Preprocessing; `samples_before_after.json`; ablasi P-* (§9.2); `preprocessing-decisions.md` |
| Boolean, TF-IDF, VSM | 25% | §6.3–6.4; Hitung Manual; fixture §7 + unit test; pembanding scikit-learn; Bab IV |
| Ranking dan Top-k | 10% | §6.6; Top-5/10 di UI; badge seri + `tie_break`; tes ranking |
| Evaluasi dan analisis | 15% | §8–9; halaman Evaluasi; `run_evaluation.py`; MAP, MRR, nDCG, κ, ablasi, BM25 grid; analisis kesalahan |
| Fungsionalitas dan antarmuka | 10% | §11–12; URL Vercel; Mode Penilaian; Bandingkan |
| Laporan dan reproducibility | 10% | README ≤ 5 perintah; seed; SHA-256; versi di-pin; `tables.md`; diagram Mermaid; CI |
| Presentasi dan kontribusi individu | 5% | §20 pembagian modul; riwayat Conventional Commits per anggota; halaman Tentang |

**Checklist syarat wajib** (sumber: PDF ketentuan UAS)

- ☐ Kelompok maksimal 3 orang; judul dan studi kasus berbeda dari kelompok lain (C.1, C.2)
- ☐ Aplikasi bisa dijalankan dan didemokan, bukan hanya desain (C.3) — **lokal dan URL Vercel**
- ☐ Dataset ≥ 100 dokumen, punya ID, teks, judul, sumber dijelaskan (C.4, E.1.1–4)
- ☐ Contoh dokumen sebelum dan sesudah diproses (E.1.5)
- ☐ Case folding, tokenisasi, stopword, stemming, normalisasi, dengan contoh tiap tahap dan pengaruhnya (E.2)
- ☐ Boolean AND, OR, NOT; hasil yang memenuhi kondisi; keterbatasannya dijelaskan (E.3)
- ☐ TF, IDF, TF-IDF, vektor dokumen dan query, cosine similarity (E.3)
- ☐ Contoh hitung manual minimal satu query dan beberapa dokumen (E.3)
- ☐ Skor similarity, urutan menurun, tampilan peringkat dan skor (E.4.1–3)
- ☐ Pilihan Top-5 dan Top-10 (E.4.4); tie-breaking (E.4.5)
- ☐ ≥ 10 query uji dengan relevance judgment berkriteria (E.5.1–2)
- ☐ Precision@5, Precision@10, Recall@10 (E.5.3–4); keterbatasan evaluasi disebut
- ☐ Analisis dokumen relevan dan tidak relevan (E.5.5)
- ☐ Perbandingan Boolean vs VSM (E.5.6), ditambah BM25, MAP, dan MRR
- ☐ Kesimpulan berdasarkan hasil uji (E.5 "Penting")
- ☐ UI: input query, tombol Search, pilihan metode, pilihan Top-k, daftar hasil, skor dan peringkat, informasi relevan (E.6.1–7)
- ☐ Source code, dataset atau tautan, requirements, README, contoh query (F.1)
- ☐ Laporan PDF lima bab + daftar pustaka (F.2), bahannya dari `docs/` dan `data/results/tables.md`
- ☐ Video demo 5–10 menit dengan tujuh topik wajib (F.3)
- ☐ Presentasi 7 menit dan tanya jawab 5 menit; semua anggota siap (F.4)
- ☐ Penggunaan AI, tutorial, dan library diungkapkan jujur (H.2) — `docs/ai-disclosure.md`
- ☐ Seluruh kode dipahami dan diverifikasi anggota (H.3)
- ☐ Sumber dataset dan referensi dicantumkan (H.4)
- ☐ Hasil dapat direproduksi dari instruksi (H.7)
- ☐ Penamaan berkas pengumpulan `UAS_IR_Kelas_Kelompok_JudulProject` (I)
- ☐ Persyaratan minimum kelulusan J.1–J.7 terpenuhi

---

## 20. Luaran, Timeline, dan Pembagian Peran

### 20.1 Luaran

| Luaran | Isi minimal | Didukung oleh repo |
| :-- | :-- | :-- |
| Source code dan dataset | kode lengkap, `corpus.csv` + tautan sumber, requirements, README, contoh query | seluruh repo; `data/eval/queries.csv`, `demo_queries.csv` |
| Laporan PDF | Bab I–V + daftar pustaka (F.2) | `docs/architecture.md` (diagram Bab III), `docs/manual-calculation.md` (Bab IV), `data/results/tables.md`, `docs/evaluation-report.md` |
| Video demo 5–10 menit | masalah dan tujuan → dataset → input query → ranking → Top-k → ringkasan evaluasi → kontribusi | usulan alur: 1′ masalah, 1′ dataset, 3′ demo (Cari, Lab, Hitung), 1′ Top-k & Bandingkan, 2′ Evaluasi, 1′ kontribusi |
| Presentasi + demo langsung | 7′ presentasi, 5′ tanya jawab | URL Vercel + cadangan lokal; Mode Penilaian untuk P@5 langsung; 5 query cadangan |
| File presentasi | slide | dibuat kelompok; tangkapan layar dari aplikasi |
| Dokumen pembagian tugas | anggota, modul, bukti commit | `/tentang` + `git shortlog -sn` |

### 20.2 Timeline (usulan; isi tanggal sesuai jadwal resmi)

Batas pengumpulan di PDF masih tertulis "[UAS]" dan presentasi di "pertemuan ke-15". Usulan durasi dalam hari kerja:

| Fase | Hari | Isi | Gerbang |
| :-- | :-- | :-- | :-- |
| 0 | H1–H2 | M0–M1: scaffold, dataset, profiling | korpus final ≥ 300 dokumen |
| 1 | H3–H6 | M2–M4: preprocessing, model, API, tes | fixture cocok; tes lulus |
| 2 | H7–H10 | M5–M6: UI | semua butir E.6 tampil |
| 3 | H8–H12 | M7 + M9: pool, anotasi manusia, evaluasi (paralel dengan fase 2) | qrels terverifikasi |
| 4 | H11–H12 | M8: deploy Vercel, README, CI | checklist §15.2 lulus |
| 5 | H13–H16 | laporan, video, slide, dua kali simulasi tanya jawab | siap presentasi |

Bila waktu lebih pendek, potong P2 lebih dulu, lalu P1. **Jangan pernah memotong P0 atau evaluasi.**

### 20.3 Pembagian peran (asumsi kelompok 3 orang)

| Anggota | Modul utama | Meninjau kode milik |
| :-- | :-- | :-- |
| A — *[nama, NIM]* | data dan evaluasi: `build_dataset.py`, preprocessing, `make_pool.py`, anotasi, `run_evaluation.py`; Bab III & IV-evaluasi | B |
| B — *[nama, NIM]* | mesin IR dan API: indeks, Boolean, VSM, BM25, ranking, `api/`, tes; Bab II & IV-algoritma | C |
| C — *[nama, NIM]* | frontend dan deploy: Next.js, design system, halaman, Vercel, README; Bab I & V, video | A |

Aturan agar nilai individu aman: setiap PR ditinjau satu orang lain; dua anotator berasal dari dua anggota berbeda; ketiganya ikut menghitung manual satu query bersama sebelum laporan ditulis; dan setiap anggota mampu menjelaskan modul anggota lain (C.8, H.3).

---

## 21. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
| :-- | :-- | :-- |
| Dataset tidak sesuai asumsi (**sudah terjadi**: lowongan TI hampir tidak ada) | studi kasus harus diganti | profiling dilakukan sebelum menulis kode; studi kasus diganti ke level pemula (§3.3) |
| Duplikat lintas kategori di sumber | dokumen kembar mendominasi hasil | dedup berbasis hash deskripsi (§4.4 langkah 4) |
| Karakter rusak (`U+FFFD`) dan teks campur bahasa | token sampah; recall turun | tahap pembersihan dan kamus normalisasi; ablasi P-NONORM |
| Sastrawi merusak istilah Inggris atau merek | hasil aneh | `stem_exceptions.txt`; ablasi P-NOSTEM; dibahas di laporan |
| Sebagian bidang punya < 40 dokumen pemula | korpus tidak seimbang | isi dari bidang lain dan catat; minimum keras 300 dokumen |
| PySastrawi tidak resmi mendukung Python 3.13+ | error di lokal (laptop memakai Python 3.14) | standarkan Python 3.12 (`.python-version`, README, CI); PySastrawi adalah Python murni sehingga kemungkinan tetap jalan, tapi tidak diandalkan |
| Cold start dan batas Vercel | demo lambat atau gagal | warm-up, indeks kecil, tanpa NumPy; **cadangan demo lokal** di laptop presentasi |
| Rewrite `/api/*` ke fungsi Python bentrok dengan routing Next.js | 404 di produksi | tidak memakai `app/api`; diverifikasi di Preview Deployment pada M8 |
| Relevance judgment subjektif | metrik tidak dapat dipercaya | kriteria bertingkat tertulis, dua anotator, κ, catatan kasus abu-abu |
| Pool tidak lengkap | Recall@10 terlalu optimistis | pool dari banyak konfigurasi; 5 dokumen acak sebagai pemeriksaan; keterbatasan ditulis |
| Label draf AI terbawa ke laporan | pelanggaran akademik (H.2, H.3) | flag `verified`, banner UI, peringatan skrip, aturan §8.4 |
| Overfitting parameter BM25 ke 15 query | kesimpulan menyesatkan | default tetap; grid hanya sebagai analisis sensitivitas |
| Kelompok lain memakai dataset sama | dianggap menyalin | aturan sampling, normalisasi, query, qrels, dan fitur sendiri; riwayat commit |
| Query baru dari dosen menghasilkan hasil kosong atau aneh | kehilangan nilai demo | pesan kosong yang informatif; Bandingkan dan Hitung Manual untuk menjelaskan; latihan dengan 20 query acak |
| Anggota tidak paham kode yang dibantu AI | nilai individu turun | review berpasangan; sesi walkthrough kode per modul; simulasi tanya jawab |
| Dataset dihapus dari Hugging Face | tidak bisa direproduksi | `corpus.csv` di-commit; snapshot dan SHA-256 di `SOURCE.json` |

---

## 22. Etika, Lisensi, dan Pengungkapan AI

- **Lisensi dataset**: MIT dari pengunggah. Lisensi itu tidak otomatis menghapus syarat penggunaan Glints atas konten aslinya, dan dataset card sendiri menulis "for educational purposes only". Karena itu proyek dipakai untuk **keperluan akademik nonkomersial**, hanya menyimpan sampel ±400 dokumen yang sudah dianonimkan, dan menautkan sumber aslinya (diizinkan butir F.1). Metode scraping sumber (reverse-engineering API tidak resmi) disebut di Bab III sebagai catatan etika.
- **Data pribadi**: email, nomor telepon, dan tautan kontak di teks lowongan dihapus. Nama perusahaan tetap ditampilkan karena merupakan informasi publik lowongan.
- **Pengungkapan AI** (`docs/ai-disclosure.md`, H.2): mencatat bagian mana yang dibantu AI (misalnya scaffold kode, draf PRD, draf label relevansi), apa yang diverifikasi sendiri oleh anggota, dan bagaimana caranya. Commit yang dibantu AI memakai footer `Co-Authored-By`.
- **Library**: semua library dan versinya dicantumkan di README dan daftar pustaka. Algoritma inti tidak memakai library jadi (§6).

---

## 23. Pertanyaan Terbuka dan Keputusan yang Diambil

### 23.1 Keputusan yang sudah diambil (bisa dikoreksi)

| Keputusan | Diambil oleh | Dasar |
| :-- | :-- | :-- |
| Dataset Glints `alflax77/glints-job-scraping` | pengguna | PRD v1 + jawaban pengguna |
| Next.js + FastAPI Python di Vercel | pengguna | jawaban pengguna |
| Target capaian "sangat tinggi" (BM25, ablasi, MAP/MRR/nDCG) | pengguna | jawaban pengguna |
| Studi kasus diganti ke **level pemula lintas 10 bidang** | Claude (dapat dikoreksi) | profiling §4.2: lowongan TI hampir tidak ada |
| Nama aplikasi "TemuKerja" | Claude | "temu kembali" + "kerja" |
| Korpus 400 dokumen (10 × 40) | Claude | cukup untuk analisis dan beban anotasi masih wajar |
| Relevansi bertingkat 0/1/2, biner ketat = 2 | Claude | agar nDCG bisa dihitung, tanpa melemahkan P@k |
| Python murni tanpa NumPy | Claude | keterjelasan dan ukuran bundle |
| Arah visual "Papan Lowongan Modern" | Claude | permintaan UI tidak monoton |
| Label relevansi draf AI diperbolehkan dengan flag `verified` | Claude | agar pipeline bisa diuji; tetap wajib diverifikasi manusia |

### 23.2 Perlu diisi atau dikonfirmasi kelompok

1. Nama, NIM, dan kelas anggota (untuk `/tentang`, laporan, dan nama berkas pengumpulan).
2. Konfirmasi judul ke dosen (keunikan antar kelompok).
3. Tanggal batas pengumpulan dan presentasi.
4. Repo GitHub publik atau privat, dan akun Vercel yang dipakai.
5. Siapa saja dua anotator untuk 30% query.

---

## 24. Glosarium

| Istilah | Arti |
| :-- | :-- |
| Korpus | kumpulan dokumen yang dicari (di sini ±400 lowongan) |
| Indeks terbalik | peta dari istilah ke daftar dokumen yang memuatnya beserta frekuensinya |
| Postings | daftar dokumen untuk satu istilah |
| TF | *term frequency*, frekuensi istilah dalam dokumen |
| DF / IDF | jumlah dokumen yang memuat istilah / kebalikan logaritmiknya (istilah langka berbobot tinggi) |
| Cosine similarity | kosinus sudut antara vektor query dan dokumen (0–1) |
| BM25 | model probabilistik dengan saturasi tf (k1) dan normalisasi panjang (b) |
| Top-k | k dokumen teratas hasil pemeringkatan |
| Tie-breaking | aturan memutus urutan dokumen yang skornya sama |
| Qrels | *query relevance judgments*, penilaian relevansi per pasangan query–dokumen |
| Pooling | menilai hanya dokumen yang muncul di hasil teratas beberapa sistem |
| P@k / R@k | presisi / recall pada k hasil teratas |
| AP / MAP | *average precision* per query / rata-ratanya atas semua query |
| MRR | rata-rata kebalikan peringkat dokumen relevan pertama |
| nDCG | ukuran kualitas peringkat dengan relevansi bertingkat |
| Cohen's κ | ukuran kesepakatan dua anotator di luar kebetulan |
| Ablasi | eksperimen mematikan satu komponen untuk mengukur pengaruhnya |
| Cold start | keterlambatan saat fungsi serverless pertama kali dijalankan |

---

## 25. Referensi

Sudah dibuka atau diverifikasi saat menyusun PRD:

- [alflax77/glints-job-scraping — Hugging Face](https://huggingface.co/datasets/alflax77/glints-job-scraping): 75.748 baris, MIT, 12 kolom; berkas dan statistik kolom diverifikasi 30 Nov 2026.
- Ketentuan Ujian Akhir Semester Sistem Temu Kembali Informasi, S1 Informatika, UPN "Veteran" Jakarta (PDF dari dosen).
- Manning, C. D., Raghavan, P., & Schütze, H. (2008). *Introduction to Information Retrieval*. Cambridge University Press. https://nlp.stanford.edu/IR-book/ — Boolean, TF-IDF, cosine, dan evaluasi.
- Robertson, S., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval*, 3(4). — BM25.
- Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS*, 20(4). — nDCG.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1). — κ.
- Adriani, M., Asian, J., Nazief, B., Tahaghoghi, S. M. M., & Williams, H. E. (2007). Stemming Indonesian: A confix-stripping approach. *ACM TALIP*, 6(4). — dasar Sastrawi.
- [PySastrawi — PyPI](https://pypi.org/project/PySastrawi/) — stemmer dan stopword bahasa Indonesia (MIT).
- [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/).

Perlu dilengkapi di daftar pustaka laporan (dokumentasi resmi): Next.js, Vercel Python Runtime, FastAPI, Pydantic, Tailwind CSS, Motion, Recharts, TanStack Query, Radix UI, KaTeX, scikit-learn, rank_bm25, Hugging Face `datasets`.
