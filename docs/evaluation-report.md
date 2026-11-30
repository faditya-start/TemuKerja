# Draf Dokumen Evaluasi

> Status: draft. Berkas `data/eval/qrels.csv` masih berisi label AI yang belum diverifikasi.
> Angka berikut hanya untuk menguji pipeline dan tidak boleh masuk laporan final.

Hasil evaluasi lengkap dan hasil per-query tersedia di:

- `data/results/evaluation.json`;
- `data/results/per_query.csv`;
- `data/results/ablation.csv`;
- `data/results/bm25_grid.csv`;
- `data/results/tables.md`.

Dokumen final harus menyertakan:

1. perbandingan Precision@5, Precision@10, Recall@10, MAP, MRR, dan nDCG@10;
2. kesepakatan anotator Cohen's kappa;
3. analisis dokumen relevan dan tidak relevan;
4. ablasi preprocessing;
5. ablasi pembobotan TF/IDF;
6. grid parameter BM25;
7. keterbatasan pool, jumlah query, dan subjektivitas relevansi;
8. kesimpulan berdasarkan hasil manusia yang terverifikasi.
