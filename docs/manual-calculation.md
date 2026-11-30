# Rangkuman Perhitungan Manual

Contoh fixture lengkap ada pada `ir.fixtures` dan dijalankan oleh
`tests/test_manual_calc.py`.

## TF-IDF dan cosine

Untuk query `D1 D2 D3` pada fixture mini:

- hitung DF untuk setiap istilah;
- hitung IDF sesuai konfigurasi yang dipakai;
- hitung bobot dokumen dan query;
- hitung dot product;
- hitung norma vektor;
- hitung cosine sebagai dot product dibagi hasil perkalian norma;
- urutkan dokumen berdasarkan cosine dan tie-break dokumen.

Nilai wajib cocok dengan hasil mesin pencarian sampai selisih `< 1e-6`.

## BM25

Skor dokumen dihitung sebagai penjumlahan kontribusi per term:

```text
score(D,Q) = sum(IDF(qi) * ((tf(qi,D) * (k1 + 1)) /
            (tf(qi,D) + k1 * (1 - b + b * |D| / avgdl))))
```

Halaman `/hitung` menampilkan langkah DF/IDF, panjang dokumen, penyebut, kontribusi
per istilah, skor akhir, serta ranking. Pengguna dapat mengubah `k1` dan `b` untuk
memahami pengaruh parameter.
