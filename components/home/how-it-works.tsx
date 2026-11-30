// Tiga tahap ini memang berurutan (preprocessing -> pembobotan -> peringkat), jadi diberi nomor.
const STEPS = [
  {
    title: "Kata dirapikan",
    body: "Huruf dikecilkan, singkatan dan istilah campur bahasa diseragamkan, kata umum dibuang, imbuhan dipotong.",
    example: (
      <>
        <s className="text-ink-muted">Dibutuhkan</s> Staf <s className="text-ink-muted">untuk</s> Melayani Pelanggan
        <span className="mx-2 text-ink-muted" aria-label="menjadi">
          ⟶
        </span>
        <span className="font-mono">staff layan langgan</span>
      </>
    ),
  },
  {
    title: "Kata diberi bobot",
    body: "Kata yang sering muncul di satu lowongan tapi jarang di lowongan lain mendapat bobot terbesar (TF-IDF, BM25).",
    example: (
      <span className="font-mono">
        idf(gudang) = 1,12 <span className="font-sans text-ink-muted">di 30 lowongan,</span> idf(milik) = 0,20{" "}
        <span className="font-sans text-ink-muted">di 251</span>
      </span>
    ),
  },
  {
    title: "Lowongan diurutkan",
    body: "Skor tertinggi di atas. Bila skornya sama, yang memuat lebih banyak kata query dan yang lebih baru didahulukan.",
    example: <span className="font-mono">cos(q, d) = q·d / (‖q‖ ‖d‖)</span>,
  },
];

export function HowItWorks() {
  return (
    <section data-help-id="home-workflow" aria-labelledby="cara-kerja" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <h2 id="cara-kerja" className="font-display text-2xl font-bold tracking-tight sm:text-3xl">
        Dari kata yang kamu ketik sampai urutan hasil
      </h2>
      <ol className="mt-8 grid gap-px overflow-hidden rounded-2xl border border-line bg-line md:grid-cols-3">
        {STEPS.map((s, i) => (
          <li key={s.title} className="flex flex-col gap-3 bg-surface p-6">
            <span className="font-display text-4xl font-extrabold text-primary/25 tabular" aria-hidden>
              {i + 1}
            </span>
            <h3 className="font-display text-lg font-semibold">{s.title}</h3>
            <p className="text-sm leading-relaxed text-ink-muted">{s.body}</p>
            <p className="mt-auto rounded-lg bg-surface-2 px-3 py-2 text-sm">{s.example}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
