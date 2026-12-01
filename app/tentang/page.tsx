import type { Metadata } from "next";
import { BookOpen, Bot, Cpu, Users } from "lucide-react";

export const metadata: Metadata = {
  title: "Tentang Proyek — TemuKerja",
  description: "Tim pengembang, ringkasan metodologi IR, pengungkapan AI, dan referensi TemuKerja.",
};

const TEAM = [
  {
    role: "Anggota A — Data & Evaluasi",
    name: "Daffa (dan anggota kelompok)",
    modules: "build_dataset.py, preprocessing, make_pool.py, anotasi qrels, run_evaluation.py",
  },
  {
    role: "Anggota B — Mesin IR & API",
    name: "Tim Pengembang",
    modules: "Indeks terbalik, Boolean parser, VSM TF-IDF, Okapi BM25, ranking, FastAPI",
  },
  {
    role: "Anggota C — Frontend & Deploy",
    name: "Tim Pengembang",
    modules: "Next.js App Router, design system Papan Lowongan, halaman analisis, deploy Render",
  },
];

const REFS = [
  "Manning, C. D., Raghavan, P., & Schütze, H. (2008). Introduction to Information Retrieval. Cambridge University Press.",
  "Robertson, S., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval, 3(4).",
  "Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. ACM TOIS, 20(4).",
  "Adriani, M., Asian, J., Nazief, B., Tahaghoghi, S. M. M., & Williams, H. E. (2007). Stemming Indonesian: A confix-stripping approach. ACM TALIP, 6(4).",
  "Dataset: alflax77/glints-job-scraping (Hugging Face, lisensi MIT, 75.748 baris).",
];

export default function TentangPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <p className="font-mono text-xs uppercase tracking-wider text-primary">Tentang Proyek</p>
      <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
        TemuKerja — Sistem Temu Kembali Lowongan Level Pemula
      </h1>
      <p className="mt-2 max-w-3xl text-sm text-ink-muted">
        Proyek Ujian Akhir Semester mata kuliah Sistem Temu Kembali Informasi, S1 Informatika, UPN &ldquo;Veteran&rdquo; Jakarta.
      </p>

      {/* Tim */}
      <section data-help-id="about-team" className="mt-8 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex items-center gap-2">
          <Users size={17} className="text-primary" aria-hidden />
          <h2 className="font-display text-lg font-semibold">Pembagian Peran &amp; Modul</h2>
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {TEAM.map((m) => (
            <div key={m.role} className="rounded-lg bg-surface-2 p-4 ring-1 ring-line">
              <p className="font-mono text-xs font-semibold text-primary">{m.role}</p>
              <p className="mt-1 font-display text-base font-semibold">{m.name}</p>
              <p className="mt-1.5 text-xs leading-relaxed text-ink-muted">{m.modules}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Metodologi */}
      <section data-help-id="about-methods" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex items-center gap-2">
          <Cpu size={17} className="text-primary" aria-hidden />
          <h2 className="font-display text-lg font-semibold">Ringkasan Metodologi</h2>
        </div>
        <div className="mt-3 grid gap-3 text-sm text-ink-muted sm:grid-cols-3">
          <div className="rounded-lg bg-surface-2 p-3.5 ring-1 ring-line">
            <h3 className="font-semibold text-ink">1. Boolean Retrieval</h3>
            <p className="mt-1 text-xs leading-relaxed">
              Parser shunting-yard dengan prioritas NOT &gt; AND &gt; OR, kurung, dan alias Indonesia (DAN/ATAU/BUKAN).
            </p>
          </div>
          <div className="rounded-lg bg-surface-2 p-3.5 ring-1 ring-line">
            <h3 className="font-semibold text-ink">2. Vector Space Model</h3>
            <p className="mt-1 text-xs leading-relaxed">
              Pembobotan TF-IDF (log10(N/df)) dan pemeringkatan Cosine Similarity yang ditulis sendiri di Python murni.
            </p>
          </div>
          <div className="rounded-lg bg-surface-2 p-3.5 ring-1 ring-line">
            <h3 className="font-semibold text-ink">3. Okapi BM25</h3>
            <p className="mt-1 text-xs leading-relaxed">
              Model probabilistik dengan saturasi frekuensi istilah (k1 = 1,5) dan normalisasi panjang dokumen (b = 0,75).
            </p>
          </div>
        </div>
      </section>

      {/* Pengungkapan AI & Library */}
      <section data-help-id="about-ai" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex items-center gap-2">
          <Bot size={17} className="text-primary" aria-hidden />
          <h2 className="font-display text-lg font-semibold">Pengungkapan Penggunaan AI &amp; Library</h2>
        </div>
        <ul className="mt-3 list-disc space-y-1.5 pl-5 text-xs leading-relaxed text-ink-muted">
          <li>
            <strong>Algoritma inti IR:</strong> Seluruh preprocessing (kecuali stemmer), indeks terbalik, Boolean, TF-IDF, cosine, BM25, ranking, dan metrik ditulis sendiri di paket <code className="font-mono text-ink">ir/</code> tanpa memanggil library jadi.
          </li>
          <li>
            <strong>Library pihak ketiga:</strong> PySastrawi (stemming Indonesia), FastAPI &amp; Pydantic (API), Next.js, Tailwind CSS, TanStack Query, Motion, dan KaTeX (UI). scikit-learn &amp; rank_bm25 hanya dipakai pada unit test pembanding di <code className="font-mono text-ink">tests/</code>.
          </li>
          <li>
            <strong>Bantuan AI:</strong> AI digunakan untuk membantu penyusunan scaffold kode, dokumentasi, dan antarmuka. Seluruh rumus, hasil perhitungan, dan pengujian diverifikasi ulang oleh anggota kelompok.
          </li>
        </ul>
      </section>

      {/* Referensi */}
      <section data-help-id="about-references" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex items-center gap-2">
          <BookOpen size={17} className="text-primary" aria-hidden />
          <h2 className="font-display text-lg font-semibold">Referensi</h2>
        </div>
        <ol className="mt-3 list-decimal space-y-1.5 pl-5 text-xs text-ink-muted">
          {REFS.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ol>
      </section>
    </div>
  );
}
