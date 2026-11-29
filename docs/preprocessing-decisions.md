# Keputusan Preprocessing

Catatan keputusan preprocessing beserta buktinya dari korpus. Bahannya untuk Bab III dan Bab IV laporan; spesifikasinya ada di PRD §6.1.

- **Korpus:** `data/processed/corpus.csv` (400 dokumen, sha256 `074d9a68…`)
- **Tanggal analisis:** 30 November 2026

## 1. Urutan pipeline

```
pembersihan → case folding → normalisasi frasa → tokenisasi → normalisasi kata → stopword → stemming
```

Normalisasi frasa harus berjalan **sebelum** tokenisasi dan stopword. Alasannya: daftar stopword Inggris (scikit-learn) memuat kata `part`, `full`, `front`, dan `back`. Kalau urutannya dibalik, frasa "part time", "full time", dan "front office" akan kehilangan kata pertamanya. Hal ini diuji di `tests/test_text.py::test_phrase_normalization_runs_before_english_stopword_split` dan `tests/test_preprocess.py::test_options_can_disable_stages_for_ablation`.

## 2. Pembersihan

Temuan dari profiling korpus (karakter non-ASCII terbanyak):

| Karakter | Jumlah | Perlakuan |
| :-- | --: | :-- |
| `•` BULLET (U+2022) | 380 | diganti spasi |
| WORD JOINER (U+2060) | 73 | dihapus (karakter format tak terlihat) |
| `–` EN DASH | 55 | diganti spasi |
| NO-BREAK SPACE (U+00A0) | 55 | dianggap spasi |
| emoji (✨ 🚀 ✅ 🎯 📌 …) | ±250 | diganti spasi |
| U+FFFD (karakter rusak hasil scraping) | ada di sumber | diganti spasi ("21�30" → "21 30") |

Selain itu: entitas HTML di-decode, aksen dilipat (é → e), tanda baca berulang diringkas ("!!!" → "!"), dan kontak (URL, email, handle, nomor HP) diganti `[kontak]`. Token `kontak` sendiri masuk stopword domain.

## 3. Normalisasi

Kamusnya ada di `data/resources/normalization.csv`: 25 aturan frasa dan 25 aturan kata. Aturan yang paling sering terpakai di korpus:

| Bentuk normal | Pemakaian | Dari |
| :-- | --: | :-- |
| `admin` | 214 | administrasi, administrative, administration |
| `sosmed` | 145 | social media, media sosial |
| `customerservice` | 128 | customer service, cs |
| `akuntansi` | 128 | accounting, akunting |
| `magang` | 110 | intern, internship |
| `msoffice` | 94 | ms office, microsoft office |
| `freshgraduate` | 93 | fresh graduate, fresh grad, lulusan baru |
| `minimal` | 49 | min |
| `fulltime` | 37 | full time, full-time, penuh waktu |
| `kasir` | 34 | cashier |

Normalisasi kata lintas bahasa (warehouse → gudang, cashier → kasir, accounting → akuntansi) dipilih karena korpus bercampur Indonesia dan Inggris. Pengaruhnya diukur dengan ablasi **P-NONORM** (PRD §9.2).

## 4. Stopword

Stopword berasal dari tiga daftar, semuanya disimpan sebagai berkas teks agar reproduksibel dan tidak perlu mengunduh NLTK:

| Daftar | Sumber | Jumlah |
| :-- | :-- | --: |
| `stopwords_id.txt` | PySastrawi 1.2.0 (MIT) | 809 |
| `stopwords_en.txt` | scikit-learn `ENGLISH_STOP_WORDS` (BSD-3, Glasgow IR Group) | 318 |
| `stopwords_domain.txt` | disusun sendiri (PRD §6.1.4) | 38 |

**Aturan DF > 80% (PRD §6.1.4):** setelah preprocessing penuh, **tidak ada** istilah yang melewati ambang itu, jadi tidak ada stopword tambahan. Istilah dengan DF tertinggi:

| Istilah | DF/N | Asal |
| :-- | --: | :-- |
| milik | 0,63 | memiliki |
| minimal | 0,55 | minimal, min |
| didik | 0,52 | pendidikan |
| tim | 0,52 | tim |
| alam | 0,50 | pengalaman, berpengalaman |
| sesuai | 0,45 | sesuai |

Istilah-istilah ini dibiarkan tetap ada. IDF sudah menurunkan bobotnya: log10(400/252) ≈ 0,20 untuk "milik", jauh di bawah istilah langka (log10(400/1) ≈ 2,60).

Perlu dicatat juga bahwa "kerja", "bekerja", dan "baru" termasuk stopword Sastrawi. Karena itu frasa "lulusan baru" harus dinormalisasi lebih dulu menjadi `freshgraduate`, supaya kata "baru" tidak hilang sebagai stopword.

## 5. Stemming

PySastrawi (Nazief–Adriani diperluas / ECS) dipakai dengan cache per kata. Memproses 400 dokumen (±112 istilah per dokumen) memakan sekitar 1,1 detik di laptop.

**Penggabungan bentuk kata yang bermanfaat** (jumlah token di korpus):

| Kata | Stem | Jumlah |
| :-- | :-- | --: |
| memiliki | milik | 250 |
| pendidikan | didik | 206 |
| kemampuan | mampu | 146 |
| laporan, melaporkan | lapor | 99 + 24 |
| pelanggan | langgan | 93 |
| pelayanan, layanan, melayani | layan | 44 + 51 + … |
| penjualan, menjual | jual | 52 + … |
| berkembang, pengembangan, mengembangkan | kembang | 77 + 49 + 38 |

**Over-stemming yang merusak makna, lalu diperbaiki** lewat `data/resources/stem_exceptions.txt`:

| Kata | Hasil Sastrawi | Diperbaiki menjadi | Alasan |
| :-- | :-- | :-- | :-- |
| pengecekan | **kece** (bahasa gaul "keren") | cek | 37 kemunculan; makna berubah total |
| mengecek | **ecek** | cek | tidak bergabung dengan "dicek" → "cek" |
| perawatan | **awat** | rawat | harus bergabung dengan merawat dan dirawat ("rawat") |
| perawat | **awat** | perawat (tetap) | profesi "perawat" ≠ kegiatan "merawat"; dibutuhkan query Q08 |
| keperawatan | **awat** | perawat | bidang keperawatan |

**Over-stemming yang dibiarkan** (dicatat sebagai keterbatasan dan bahan analisis):

| Kata | Stem | Kenapa dibiarkan |
| :-- | :-- | :-- |
| pengalaman, berpengalaman | alam | "alam" (nature) hampir tidak muncul di lowongan, jadi tidak terjadi tabrakan makna |
| terkemuka | muka | jarang dan tidak memengaruhi query uji |
| perbaikan | baik | kata sifat "baik" sudah dibuang sebagai stopword sebelum stemming, jadi tidak bertabrakan |
| pemasaran | pasar | maknanya masih dekat ("market") |
| pengetahuan | tahu | jarang muncul sebagai makanan di korpus lowongan |

**Keterbatasan:** Sastrawi tidak memotong akhiran Inggris, sehingga `operations` ≠ `operation` dan `skills` ≠ `skill`. Stemmer Porter untuk token berbahasa Inggris dicatat sebagai pekerjaan P2. Pengaruh stemming secara keseluruhan diukur dengan ablasi **P-NOSTEM**.

## 6. Contoh sebelum dan sesudah

Lima contoh dari lima bidang (seed 42) dihasilkan oleh `scripts/export_samples.py` ke `data/processed/samples_before_after.json`:

| doc_id | Bidang | Judul | Token | Dibuang (stopword) | Istilah | Istilah unik |
| :-- | :-- | :-- | --: | --: | --: | --: |
| JOB-0169 | CSR | Crew Outlet | 74 | 22 | 52 | 47 |
| JOB-0007 | ADM | Admin Operational | 350 | 109 | 241 | 113 |
| JOB-0235 | FNB | Waiter / Waitress | 153 | 54 | 99 | 81 |
| JOB-0046 | SLS | Business Development (IT Consultant) Surakarta | 152 | 47 | 105 | 80 |
| JOB-0278 | LOG | Stock Controller / Stock Keeper | 198 | 66 | 132 | 87 |

Rata-rata, stopword removal membuang ±32% token. Contoh lengkap per tahap ditampilkan di halaman Lab Preprocessing (M6).
