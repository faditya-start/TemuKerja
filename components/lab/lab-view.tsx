"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowRight, RotateCcw, Shuffle, Sparkles } from "lucide-react";
import { motion } from "motion/react";
import { useState } from "react";
import { ErrorState } from "@/components/states";
import { api } from "@/lib/api";
import { int } from "@/lib/format";
import { useDebounced } from "@/lib/use-debounced";
import type { PreprocessOptionsInput } from "@/lib/types";

const EXAMPLES = [
  {
    label: "Contoh PRD (Admin Gudang)",
    text: "Dibutuhkan Segera!!! Admin Gudang (Fresh Graduate) – Pria/Wanita usia 21\uFFFD30 thn, min. SMA/SMK, bisa Part-Time. Hub: 0812-3456-7890 atau loker@contoh.co.id",
  },
  {
    label: "Campur Bahasa (Barista)",
    text: "Dicari Barista Part-Time / Paruh Waktu untuk Coffee Shop. Fresh graduate dipersilakan, pengalaman min. 0-1 thn, siap kerja shift & melayani pelanggan dengan ramah.",
  },
  {
    label: "Over-stemming & Singkatan",
    text: "Lowongan Customer Service Online Shop (CS Olshop) — punya SIM C, menguasai Ms Office & e-commerce, pengalaman tidak diutamakan.",
  },
];

const STAGE_EFFECTS: {
  key: keyof PreprocessOptionsInput;
  title: string;
  effect: string;
}[] = [
  {
    key: "clean",
    title: "1. Pembersihan",
    effect: "Membuang HTML, URL, email, nomor telepon, bullet, dan karakter rusak U+FFFD agar token sampah tidak masuk indeks.",
  },
  {
    key: "casefold",
    title: "2. Case Folding",
    effect: "Menyamakan huruf besar dan kecil ('Admin' = 'admin') supaya variasi kapitalisasi tetap cocok.",
  },
  {
    key: "normalize",
    title: "3. Normalisasi",
    effect: "Menyatukan frasa campur bahasa dan singkatan ('part time' / 'paruh waktu' -> 'parttime', 'thn' -> 'tahun') sebelum & sesudah tokenisasi.",
  },
  {
    key: "stopword",
    title: "4. Stopword Removal",
    effect: "Membuang kata umum (ID + EN) dan kata boilerplate lowongan ('dibutuhkan', 'segera', 'pt') untuk menekan noise dan ukuran indeks.",
  },
  {
    key: "stem",
    title: "5. Stemming (Sastrawi)",
    effect: "Mengembalikan kata berimbuhan ke kata dasar ('melayani', 'pelayanan' -> 'layan') untuk menaikkan recall, meski berisiko over-stemming.",
  },
];

export function LabView() {
  const [text, setText] = useState(EXAMPLES[0].text);
  const [docId, setDocId] = useState<string | null>(null);
  const [opts, setOpts] = useState<PreprocessOptionsInput>({
    clean: true,
    casefold: true,
    normalize: true,
    stopword: true,
    stem: true,
  });

  const debouncedText = useDebounced(text, 250);

  const q = useQuery({
    queryKey: ["preprocess", docId ?? debouncedText, opts],
    queryFn: () =>
      api.preprocess(docId ? { doc_id: docId, ...opts } : { text: debouncedText, ...opts }),
    enabled: docId !== null || debouncedText.trim().length > 0,
  });

  function pickRandomDoc() {
    const n = Math.floor(Math.random() * 400) + 1;
    const id = `JOB-${String(n).padStart(4, "0")}`;
    setDocId(id);
  }

  function toggleOpt(key: keyof PreprocessOptionsInput) {
    setOpts((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function resetAll() {
    setDocId(null);
    setText(EXAMPLES[0].text);
    setOpts({ clean: true, casefold: true, normalize: true, stopword: true, stem: true });
  }

  const data = q.data;
  const removedSet = new Set(data?.removed_stopwords ?? []);
  const keptBeforeStem = data ? data.tokens.filter((t) => !removedSet.has(t.toLowerCase())) : [];

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-wider text-primary">Lab Preprocessing</p>
          <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
            Lihat Isi Pipeline Teks
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-ink-muted">
            Pipeline yang sama persis dijalankan untuk dokumen dan query. Matikan atau nyalakan tiap tahap untuk melihat pengaruhnya ke token.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={pickRandomDoc}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium shadow-paper hover:border-ink-muted"
          >
            <Shuffle size={15} aria-hidden /> Dokumen acak korpus
          </button>
          <button
            type="button"
            onClick={resetAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-sm font-medium text-ink-muted hover:text-ink"
          >
            <RotateCcw size={15} aria-hidden /> Reset
          </button>
        </div>
      </div>

      {/* Input & contoh */}
      <section data-help-id="lab-input" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="lab-input" className="text-sm font-semibold">
            {docId ? `Teks dari dokumen ${docId}` : "Teks masukan bebas"}
          </label>
          <div className="flex flex-wrap gap-1.5">
            {EXAMPLES.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => {
                  setDocId(null);
                  setText(ex.text);
                }}
                className="rounded-md bg-surface-2 px-2.5 py-1 text-xs font-medium text-ink-muted ring-1 ring-line hover:text-ink"
              >
                {ex.label}
              </button>
            ))}
          </div>
        </div>
        <textarea
          id="lab-input"
          rows={3}
          value={docId && data ? data.original : text}
          onChange={(e) => {
            setDocId(null);
            setText(e.target.value);
          }}
          placeholder="Tempel judul atau deskripsi lowongan di sini..."
          className="mt-2.5 w-full rounded-lg border border-line bg-bg/60 p-3 font-sans text-sm focus:border-primary focus:outline-none"
        />

        {/* Toggle per tahap */}
        <div data-help-id="lab-toggles" className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-ink-muted">Saklar tahap:</span>
          {STAGE_EFFECTS.map((s) => {
            const on = opts[s.key];
            return (
              <button
                key={s.key}
                type="button"
                role="switch"
                aria-checked={on}
                onClick={() => toggleOpt(s.key)}
                className={`rounded-full px-3 py-1 text-xs font-medium ring-1 transition-colors ${
                  on
                    ? "bg-primary text-primary-ink ring-primary"
                    : "bg-surface-2 text-ink-muted ring-line hover:text-ink"
                }`}
              >
                {s.title}: {on ? "Nyala" : "Mati"}
              </button>
            );
          })}
        </div>

        {/* Ringkasan angka */}
        {data && (
          <div className="mt-4 grid grid-cols-2 gap-2 border-t border-line pt-4 sm:grid-cols-5">
            <StatPill label="Karakter awal" value={int(data.counts.chars_original)} />
            <StatPill label="Token" value={int(data.counts.tokens)} />
            <StatPill label="Aturan normalisasi" value={int(data.counts.normalization_hits)} />
            <StatPill label="Stopword dibuang" value={int(data.counts.removed_stopwords)} />
            <StatPill label="Istilah akhir (unik)" value={`${int(data.counts.terms)} (${int(data.counts.unique_terms)})`} />
          </div>
        )}
      </section>

      {q.isError && (
        <div className="mt-6">
          <ErrorState title="Gagal memproses teks" message={q.error.message} onRetry={() => q.refetch()} />
        </div>
      )}

      {/* Pipeline 6 tahap */}
      {data && (
        <section data-help-id="lab-pipeline" aria-label="Tahapan preprocessing" className="mt-6">
          <div className="grid gap-3 lg:grid-cols-6">
            <StageCard
              step={1}
              title="Pembersihan"
              active={opts.clean}
              count={`${int(data.counts.chars_cleaned)} kar`}
            >
              <p className="break-words font-mono text-xs text-ink-muted">{data.cleaned}</p>
            </StageCard>

            <StageCard
              step={2}
              title="Case Folding"
              active={opts.casefold}
              count="lowercase"
            >
              <p className="break-words font-mono text-xs text-ink-muted">{data.casefolded}</p>
            </StageCard>

            <StageCard
              step={3}
              title="Normalisasi"
              active={opts.normalize}
              count={`${data.normalization_hits.length} aturan`}
            >
              <p className="break-words font-mono text-xs text-ink-muted">{data.normalized}</p>
              {data.normalization_hits.length > 0 && (
                <ul className="mt-2 space-y-1 border-t border-line pt-2 text-[11px]">
                  {data.normalization_hits.map((h, i) => (
                    <li key={`${h.from}-${i}`} className="font-mono text-primary">
                      {h.from} &rarr; {h.to}
                    </li>
                  ))}
                </ul>
              )}
            </StageCard>

            <StageCard
              step={4}
              title="Tokenisasi"
              active
              count={`${data.tokens.length} token`}
            >
              <div className="flex flex-wrap gap-1">
                {data.tokens.map((t, i) => (
                  <span
                    key={`${t}-${i}`}
                    className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-xs ring-1 ring-line"
                  >
                    {t}
                  </span>
                ))}
              </div>
            </StageCard>

            <StageCard
              step={5}
              title="Stopword"
              active={opts.stopword}
              count={`-${data.removed_stopwords.length}`}
            >
              <div className="flex flex-wrap gap-1">
                {data.tokens.map((t, i) => {
                  const isStop = opts.stopword && removedSet.has(t.toLowerCase());
                  return (
                    <motion.span
                      key={`${t}-${i}`}
                      initial={{ opacity: 0.7 }}
                      animate={{ opacity: isStop ? 0.45 : 1 }}
                      className={`rounded px-1.5 py-0.5 font-mono text-xs ring-1 ${
                        isStop
                          ? "bg-danger/10 text-danger line-through ring-danger/30"
                          : "bg-surface-2 text-ink ring-line"
                      }`}
                    >
                      {t}
                    </motion.span>
                  );
                })}
              </div>
            </StageCard>

            <StageCard
              step={6}
              title="Stemming"
              active={opts.stem}
              count={`${data.terms.length} istilah`}
              isLast
            >
              <div className="flex flex-wrap gap-1">
                {data.terms.map((term, i) => {
                  const orig = keptBeforeStem[i];
                  const changed = opts.stem && orig && orig !== term;
                  return (
                    <motion.span
                      key={`${term}-${i}`}
                      layout
                      className={`rounded px-1.5 py-0.5 font-mono text-xs ring-1 ${
                        changed
                          ? "bg-marker/70 font-semibold text-marker-ink ring-warning/40"
                          : "bg-surface-2 text-ink ring-line"
                      }`}
                      title={changed ? `Bentuk sebelum stem: ${orig}` : undefined}
                    >
                      {changed ? (
                        <>
                          <span className="opacity-60 line-through">{orig}</span> &rarr; {term}
                        </>
                      ) : (
                        term
                      )}
                    </motion.span>
                  );
                })}
              </div>
            </StageCard>
          </div>
        </section>
      )}

      {/* Pengaruh pada retrieval (E.2) */}
      <section data-help-id="lab-effects" className="mt-8 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-primary" aria-hidden />
          <h2 className="font-display text-lg font-semibold">Pengaruh Setiap Tahap pada Retrieval</h2>
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {STAGE_EFFECTS.map((s) => (
            <div key={s.key} className="rounded-lg bg-surface-2 p-3 ring-1 ring-line">
              <p className="text-xs font-semibold text-ink">{s.title}</p>
              <p className="mt-1 text-xs leading-relaxed text-ink-muted">{s.effect}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function StatPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-surface-2 px-3 py-2 ring-1 ring-line">
      <div className="text-[11px] text-ink-muted">{label}</div>
      <div className="font-mono text-sm font-semibold tabular">{value}</div>
    </div>
  );
}

function StageCard({
  step,
  title,
  active,
  count,
  isLast = false,
  children,
}: {
  step: number;
  title: string;
  active: boolean;
  count: string;
  isLast?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className="relative flex flex-col">
      <div
        className={`flex-1 rounded-xl border p-4 shadow-paper transition-opacity ${
          active ? "border-line bg-surface" : "border-dashed border-line bg-surface/50 opacity-65"
        }`}
      >
        <div className="flex items-center justify-between gap-2 border-b border-line pb-2">
          <span className="font-display text-sm font-semibold">
            {step}. {title}
          </span>
          <span className="rounded bg-surface-2 px-1.5 py-0.5 font-mono text-[11px] text-ink-muted">
            {active ? count : "mati"}
          </span>
        </div>
        <div className="mt-3 max-h-60 overflow-y-auto">{children}</div>
      </div>
      {!isLast && (
        <div className="flex items-center justify-center py-1 text-ink-muted lg:hidden" aria-hidden>
          <ArrowDown size={16} />
        </div>
      )}
      {!isLast && (
        <div
          className="pointer-events-none absolute -right-2.5 top-1/2 z-10 hidden -translate-y-1/2 rounded-full bg-bg p-0.5 text-ink-muted lg:block"
          aria-hidden
        >
          <ArrowRight size={14} />
        </div>
      )}
    </div>
  );
}
