# Pengungkapan Penggunaan AI

## Ruang lingkup penggunaan

AI digunakan sebagai alat bantu untuk menulis dan meninjau kode, konfigurasi, dokumentasi,
serta mengusulkan draf judgement awal pada tahap evaluasi.

Anggota kelompok bertanggung jawab atas:

- memahami dan memverifikasi seluruh implementasi;
- memeriksa source code, dataset, dan rumus;
- melakukan anotasi relevansi manusia;
- meninjau hasil serta kesimpulan laporan.

## Library dan referensi implementasi

- PySastrawi untuk stemming bahasa Indonesia;
- FastAPI dan Pydantic untuk API;
- Next.js dan React untuk aplikasi web;
- Pandas dan Hugging Face `datasets` hanya dipakai pada pipeline pembentukan data, bukan
  pada runtime pencarian Vercel;
- `rank-bm25` dan scikit-learn hanya dipakai sebagai pembanding pada pengujian.

Implementasi utama Boolean Retrieval, TF-IDF, cosine similarity, BM25, ranking, serta
metrik ditulis sendiri dan dilengkapi dengan unit test serta contoh perhitungan manual.

## Keterbatasan qrels

Berita atau label relevansi yang diberi tanda `verified=false` adalah draf AI dan belum
layak digunakan sebagai hasil evaluasi final. Angka evaluasi saat ini hanya menguji
pipeline. Setelah anotasi manusia pada Milestone M9, `verified` harus diperbarui dan
banner draf AI wajib dihapus.
