"use client";

import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Database, ExternalLink } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { BidangChip } from "@/components/search/bits";
import { ErrorState, ResultSkeleton } from "@/components/states";
import { api } from "@/lib/api";
import { BIDANG, bidangColor } from "@/lib/bidang";
import { educationLabel, int, jobTypeLabel, num } from "@/lib/format";

const PIPELINE_LABELS: Record<string, string> = {
  "1_source_rows": "Baris mentah Glints",
  "2_after_clean": "Setelah pembersihan (>= 60 kata)",
  "3_after_dedup": "Setelah deduplikasi",
  "4_entry_level": "Level pemula (0–1 thn / magang)",
  "5_mapped_to_bidang": "Terpetakan ke 10 bidang",
  "6_corpus": "Korpus final (sampling berstrata)",
};

export function DatasetView() {
  const [page, setPage] = useState(1);
  const [bidangFilter, setBidangFilter] = useState<string>("");

  const statsQ = useQuery({ queryKey: ["stats"], queryFn: api.stats, staleTime: 300_000 });
  const docsQ = useQuery({
    queryKey: ["documents", page, bidangFilter],
    queryFn: () => api.documents(page, 15, bidangFilter || null),
  });

  const stats = statsQ.data;
  const maxHist = stats ? Math.max(...stats.length_histogram.map((h) => h.count), 1) : 1;
  const maxStep = stats?.pipeline ? Math.max(...Object.values(stats.pipeline.steps), 1) : 1;
  const totalPages = docsQ.data ? Math.max(1, Math.ceil(docsQ.data.total / docsQ.data.size)) : 1;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-wider text-primary">Dataset &amp; Korpus</p>
        <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
          Profil Korpus TemuKerja
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-ink-muted">
          Dari 75.748 baris data mentah Glints menjadi 400 lowongan level pemula yang bersih, teranonimkan, dan tersebar merata di 10 bidang.
        </p>
      </div>

      {statsQ.isPending && (
        <div data-help-id="dataset-kpis" className="mt-6">
          <ResultSkeleton count={3} />
        </div>
      )}

      {statsQ.isError && (
        <div data-help-id="dataset-kpis" className="mt-6">
          <ErrorState title="Gagal memuat statistik dataset" message={statsQ.error.message} onRetry={() => statsQ.refetch()} />
        </div>
      )}

      {stats && (
        <>
          {/* Ringkasan bento */}
          <section data-help-id="dataset-kpis" className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard label="Dokumen terindeks (N)" value={int(stats.n_docs)} sub="10 bidang × 40 dokumen" />
            <KpiCard label="Ukuran kosakata" value={int(stats.vocabulary_size)} sub={`${int(stats.total_postings)} postings`} />
            <KpiCard label="Rata-rata panjang (avgdl)" value={num(stats.avgdl, 1)} sub={`min ${stats.min_len} · maks ${stats.max_len} token`} />
            <div className="rounded-xl border border-line bg-surface p-4 shadow-paper">
              <div className="flex items-center gap-1.5 text-xs font-medium text-ink-muted">
                <Database size={14} aria-hidden /> Sumber Data
              </div>
              <div className="mt-1 font-display text-base font-semibold">
                {stats.source?.dataset ?? "alflax77/glints-job-scraping"}
              </div>
              <div className="mt-1 flex items-center justify-between text-xs text-ink-muted">
                <span>Lisensi: {stats.source?.license ?? "MIT"}</span>
                {stats.source?.url && (
                  <a
                    href={stats.source.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-primary hover:underline"
                  >
                    Hugging Face <ExternalLink size={11} />
                  </a>
                )}
              </div>
            </div>
          </section>

          {/* Diagram corong + sebaran bidang */}
          <section className="mt-6 grid gap-4 lg:grid-cols-2">
            {stats.pipeline && (
              <div data-help-id="dataset-pipeline" className="rounded-xl border border-line bg-surface p-5 shadow-paper">
                <h2 className="font-display text-base font-semibold">
                  Corong Pembentukan Korpus (seed = {stats.pipeline.seed})
                </h2>
                <div className="mt-4 space-y-2.5">
                  {Object.entries(stats.pipeline.steps).map(([k, val]) => {
                    const pct = Math.max(4, Math.round((val / maxStep) * 100));
                    return (
                      <div key={k} className="text-xs">
                        <div className="flex justify-between">
                          <span className="text-ink-muted">{PIPELINE_LABELS[k] ?? k}</span>
                          <span className="font-mono font-semibold tabular">{int(val)}</span>
                        </div>
                        <div className="mt-1 h-2.5 overflow-hidden rounded-full bg-surface-2 ring-1 ring-line">
                          <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            <div className="rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-base font-semibold">Sebaran Tipe &amp; Pendidikan</h2>
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Tipe Pekerjaan</h3>
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {Object.entries(stats.job_type).map(([k, v]) => (
                      <li key={k} className="flex justify-between border-b border-line/60 pb-1">
                        <span>{jobTypeLabel(k)}</span>
                        <span className="font-mono font-semibold tabular">{int(v)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Pendidikan</h3>
                  <ul className="mt-2 space-y-1.5 text-xs">
                    {Object.entries(stats.education).map(([k, v]) => (
                      <li key={k} className="flex justify-between border-b border-line/60 pb-1">
                        <span>{educationLabel(k)}</span>
                        <span className="font-mono font-semibold tabular">{int(v)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
              <div className="mt-4 border-t border-line pt-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-ink-muted">10 Bidang (kandidat tersedia &rarr; diambil 40)</h3>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {stats.bidang.map((b) => (
                    <span
                      key={b.code}
                      className="inline-flex items-center gap-1.5 rounded-md bg-surface-2 px-2 py-1 text-xs ring-1 ring-line"
                    >
                      <span className="h-2 w-2 rounded-full" style={{ background: bidangColor(b.code) }} aria-hidden />
                      <span className="font-mono font-semibold">{b.code}</span>
                      <span className="text-ink-muted">{b.count}</span>
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </section>

          {/* Histogram panjang & Top-20 DF */}
          <section className="mt-6 grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-base font-semibold">Histogram Panjang Dokumen (token)</h2>
              <div className="mt-4 flex h-44 items-end gap-1.5 border-b border-line pb-2">
                {stats.length_histogram.map((h) => {
                  const pct = Math.max(4, Math.round((h.count / maxHist) * 100));
                  return (
                    <div key={h.bin} className="group flex flex-1 flex-col items-center justify-end h-full">
                      <span className="mb-1 hidden font-mono text-[10px] text-ink-muted group-hover:block">
                        {h.count}
                      </span>
                      <div
                        className="w-full rounded-t bg-primary/80 transition-colors group-hover:bg-primary"
                        style={{ height: `${pct}%` }}
                        title={`${h.bin}–${h.bin + 24} token: ${h.count} dokumen`}
                      />
                    </div>
                  );
                })}
              </div>
              <div className="mt-1 flex justify-between font-mono text-[10px] text-ink-muted">
                <span>{stats.length_histogram[0]?.bin ?? 0}</span>
                <span>token per dokumen</span>
                <span>{stats.length_histogram[stats.length_histogram.length - 1]?.bin ?? 0}+</span>
              </div>
            </div>

            <div className="rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-base font-semibold">20 Istilah dengan DF Tertinggi</h2>
              <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-xs sm:grid-cols-4">
                {stats.top_df_terms.map((t) => (
                  <div key={t.term} className="flex items-center justify-between border-b border-line/60 py-1 font-mono">
                    <span className="truncate pr-1">{t.term}</span>
                    <span className="text-ink-muted tabular">{t.df}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          {/* Contoh sebelum vs sesudah preprocessing */}
          {stats.samples && stats.samples.length > 0 && (
            <section data-help-id="dataset-samples" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-lg font-semibold">Contoh Dokumen Sebelum &amp; Sesudah Preprocessing</h2>
              <p className="mt-1 text-xs text-ink-muted">
                Cuplikan nyata dari korpus untuk memperlihatkan efek pembersihan, normalisasi, stopword, dan stemming.
              </p>
              <div className="mt-4 space-y-4">
                {stats.samples.slice(0, 3).map((s) => (
                  <div key={s.doc_id} className="rounded-lg border border-line bg-surface-2/50 p-4">
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <Link href={`/lowongan/${s.doc_id}`} className="font-mono font-semibold text-primary hover:underline">
                        {s.doc_id}
                      </Link>
                      <BidangChip code={s.bidang} label={s.bidang} />
                      <span className="font-medium">{s.title}</span>
                    </div>
                    <div className="mt-3 grid gap-3 md:grid-cols-2">
                      <div>
                        <div className="text-[11px] font-semibold uppercase text-ink-muted">Sebelum</div>
                        <p className="mt-1 line-clamp-4 rounded bg-surface p-2.5 font-mono text-xs text-ink-muted ring-1 ring-line">
                          {s.raw_text}
                        </p>
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold uppercase text-ink-muted">
                          Sesudah ({s.terms.length} istilah akhir)
                        </div>
                        <p className="mt-1 line-clamp-4 rounded bg-surface p-2.5 font-mono text-xs text-ink ring-1 ring-line">
                          {s.terms.slice(0, 35).join(" · ")}
                          {s.terms.length > 35 ? " …" : ""}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {/* Penjelajah dokumen */}
      <section data-help-id="dataset-explorer" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-semibold">Penjelajah Dokumen Korpus</h2>
            <p className="text-xs text-ink-muted">
              {docsQ.data ? `${int(docsQ.data.total)} dokumen` : "Memuat..."}
            </p>
          </div>
          <select
            value={bidangFilter}
            onChange={(e) => {
              setBidangFilter(e.target.value);
              setPage(1);
            }}
            aria-label="Filter bidang dokumen"
            className="rounded-lg border border-line bg-surface-2 px-3 py-1.5 text-sm"
          >
            <option value="">Semua 10 bidang</option>
            {BIDANG.map((b) => (
              <option key={b.code} value={b.code}>
                {b.code} — {b.label}
              </option>
            ))}
          </select>
        </div>

        {docsQ.data && (
          <>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-line text-left text-xs text-ink-muted">
                    <th className="py-2 pr-3 font-medium">ID</th>
                    <th className="py-2 pr-3 font-medium">Judul Lowongan</th>
                    <th className="py-2 pr-3 font-medium">Perusahaan</th>
                    <th className="py-2 pr-3 font-medium">Lokasi</th>
                    <th className="py-2 pr-3 font-medium">Bidang</th>
                    <th className="py-2 font-medium">Tipe</th>
                  </tr>
                </thead>
                <tbody>
                  {docsQ.data.items.map((d) => (
                    <tr key={d.doc_id} className="border-t border-line hover:bg-surface-2/60">
                      <td className="py-2 pr-3 font-mono text-xs">
                        <Link href={`/lowongan/${d.doc_id}`} className="text-primary hover:underline">
                          {d.doc_id}
                        </Link>
                      </td>
                      <td className="py-2 pr-3 font-medium">
                        <Link href={`/lowongan/${d.doc_id}`} className="hover:underline">
                          {d.title}
                        </Link>
                      </td>
                      <td className="py-2 pr-3 text-xs text-ink-muted">{d.company}</td>
                      <td className="py-2 pr-3 text-xs text-ink-muted">{d.location}</td>
                      <td className="py-2 pr-3">
                        <BidangChip code={d.bidang} label={d.bidang} />
                      </td>
                      <td className="py-2 text-xs text-ink-muted">{jobTypeLabel(d.job_type)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-line pt-3 text-xs">
              <span className="text-ink-muted">
                Halaman {page} dari {totalPages}
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="inline-flex items-center gap-1 rounded-md border border-line px-2.5 py-1 disabled:opacity-40"
                >
                  <ChevronLeft size={14} aria-hidden /> Sebelumnya
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="inline-flex items-center gap-1 rounded-md border border-line px-2.5 py-1 disabled:opacity-40"
                >
                  Berikutnya <ChevronRight size={14} aria-hidden />
                </button>
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}

function KpiCard({ label, value, sub }: { label: string; value: string; sub: string }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-4 shadow-paper">
      <div className="text-xs font-medium text-ink-muted">{label}</div>
      <div className="mt-1 font-mono text-2xl font-bold tabular">{value}</div>
      <div className="mt-0.5 text-xs text-ink-muted">{sub}</div>
    </div>
  );
}
