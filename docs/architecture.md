# Arsitektur TemuKerja

```mermaid
flowchart LR
  A[Glints Dataset] --> B[build_dataset.py]
  B --> C[corpus.csv]
  C --> D[Preprocessing]
  D --> E[Inverted Index]
  E --> F[Boolean]
  E --> G[VSM TF-IDF]
  E --> H[BM25]
  F --> I[FastAPI /api]
  G --> I
  H --> I
  I --> J[Next.js UI]
  K[evaluation.json] --> I
```

## Alur runtime

1. Next.js melayani halaman dan aset statis.
2. Permintaan `/api/*` diteruskan ke FastAPI lokal saat development.
3. Di Vercel, `/api/*` dipetakan ke `api/index.py`.
4. `SearchEngine` memuat korpus dan indeks sekali per instance Python.
5. Query diproses melalui jalur preprocessing yang sama dengan dokumen.
6. Hasil pencarian, penjelasan skor, dan evaluasi dikembalikan sebagai JSON.

## Komponen data

- `data/processed/corpus.csv`: korpus final berjumlah sekitar 400 dokumen.
- `data/index/default.json`: indeks terbalik yang sudah dibangun.
- `data/resources/`: kamus normalisasi, stopword, stem exception, dan pemetaan bidang.
- `data/eval/`: query uji dan qrels.
- `data/results/`: hasil evaluasi, ablasi, dan grid parameter.
