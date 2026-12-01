"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ChevronDown, Info } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { ErrorState, ResultSkeleton } from "@/components/states";
import { api } from "@/lib/api";
import { int, num } from "@/lib/format";
import type { EvaluationResponse } from "@/lib/types";

/** Kartu hijau yang hanya muncul setelah M9: label manusia terverifikasi (PRD §8.3). */
function AgreementCard({ a }: { a: NonNullable<EvaluationResponse["agreement"]> }) {
  const doubleQueries = a.fully_double_annotated_queries?.length ?? 0;
  return (
    <div className="mt-6 rounded-xl border border-success/40 bg-success-bg p-4 text-sm">
      <p className="font-semibold text-ink">Anotasi manusia terverifikasi</p>
      <p className="mt-1 text-xs text-ink-muted">
        {int(a.annotated)} dari {int(a.total_pool)} dokumen dinilai.
        {a.mode === "single" &&
          " Mode anotasi tunggal: kesepakatan antar-anotator belum bisa dihitung, jadi sebutkan ini sebagai keterbatasan evaluasi."}
        {a.mode !== "single" && a.agreement_rate != null && (
          <>
            {" "}
            Pada {int(a.double_annotated ?? a.annotated)} dokumen yang dinilai dua anotator: agreement{" "}
            {num(a.agreement_rate, 3)}, weighted Cohen κ{" "}
            {a.weighted_kappa == null ? "tidak tersedia" : num(a.weighted_kappa, 3)}.
          </>
        )}
        {a.mode === "mixed" && (
          <>
            {" "}
            {int(doubleQueries)} dari {int(a.total_queries ?? 0)} query dinilai penuh oleh dua anotator.
          </>
        )}
      </p>
    </div>
  );
}

const MODEL_NAMES: { key: "vsm" | "bm25" | "boolean_rerank" | "boolean"; label: string }[] = [
  { key: "bm25", label: "Okapi BM25" },
  { key: "vsm", label: "VSM (TF-IDF + Cosine)" },
  { key: "boolean_rerank", label: "Boolean + Rerank BM25" },
  { key: "boolean", label: "Boolean Murni" },
];

export function EvalView() {
  const q = useQuery({ queryKey: ["evaluation"], queryFn: api.evaluation, staleTime: 300_000 });
  const [openQid, setOpenQid] = useState<string | null>("Q01");

  const data = q.data;

  // Hitung baseline dan skala heatmap BM25.
  const preBaseVsm = data?.preprocessing_ablation.find((r) => r.code === "P-FULL")?.vsm.map ?? 0;
  const preBaseBm25 = data?.preprocessing_ablation.find((r) => r.code === "P-FULL")?.bm25.map ?? 0;
  const weightBase = data?.weighting_ablation.find((r) => r.code === "W-RAW")?.map ?? 0;

  const gridK1 = data ? Array.from(new Set(data.bm25_grid.map((g) => g.k1))) : [];
  const gridB = data ? Array.from(new Set(data.bm25_grid.map((g) => g.b))) : [];
  const gridMin = data ? Math.min(...data.bm25_grid.map((g) => g.map)) : 0;
  const gridMax = data ? Math.max(...data.bm25_grid.map((g) => g.map)) : 1;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-wider text-primary">Evaluasi &amp; Ablasi</p>
        <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
          Evaluasi 15 Query Uji
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-ink-muted">
          Perbandingan Boolean, Boolean+Rerank, VSM, dan Okapi BM25 dengan metrik P@5, P@10, R@10, MAP, MRR, dan nDCG@10.
        </p>
      </div>

      {q.isPending && (
        <div className="mt-6">
          <ResultSkeleton count={3} />
        </div>
      )}

      {q.isError && (
        <div className="mt-6">
          <ErrorState title="Gagal memuat hasil evaluasi" message={q.error.message} onRetry={() => q.refetch()} />
        </div>
      )}

      {data && (
        <>
          {/* Banner Draf AI (PRD §8.4) */}
          {data.is_draft && (
            <div
              role="alert"
              className="mt-6 flex items-start gap-3 rounded-xl border border-warning/50 bg-warning-bg p-4 text-sm"
            >
              <AlertTriangle size={18} className="mt-0.5 shrink-0 text-warning" aria-hidden />
              <div>
                <p className="font-semibold text-ink">
                  Qrels berisi label draf AI yang belum diverifikasi
                </p>
                <p className="mt-0.5 text-xs text-ink-muted">
                  {data.warning ??
                    "Sebagian atau seluruh baris di data/eval/qrels.csv masih berstatus verified = false. Angka ini hanya untuk verifikasi pipeline sebelum anotasi manusia (M9)."}
                </p>
              </div>
            </div>
          )}

          {!data.is_draft && data.agreement && <AgreementCard a={data.agreement} />}

          {/* Kartu metrik utama per model */}
          <section data-help-id="eval-metrics" className="mt-6 grid gap-4 md:grid-cols-2">
            {MODEL_NAMES.map(({ key, label }) => {
              const m = data.models[key];
              return (
                <div key={key} className="rounded-xl border border-line bg-surface p-5 shadow-paper">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="font-display text-lg font-semibold">{label}</h2>
                    {key === "boolean" && (
                      <span className="rounded bg-surface-2 px-2 py-0.5 text-[11px] text-ink-muted ring-1 ring-line">
                        Urut doc_id (tanpa skor)
                      </span>
                    )}
                  </div>
                  <div className="mt-4 grid grid-cols-3 gap-3 sm:grid-cols-6">
                    <MetricBox label="MAP" val={m.map} highlight />
                    <MetricBox label="P@5" val={m.p5} />
                    <MetricBox label="P@10" val={m.p10} />
                    <MetricBox label="R@10" val={m.r10} />
                    <MetricBox label="MRR" val={m.mrr} />
                    <MetricBox label="nDCG@10" val={m.ndcg10} />
                  </div>
                  {key === "boolean" && m.set_precision !== undefined && (
                    <p className="mt-3 border-t border-line pt-2.5 font-mono text-xs text-ink-muted">
                      Metrik himpunan penuh: Precision {num(m.set_precision, 3)} · Recall {num(m.set_recall ?? 0, 3)} · F1 {num(m.set_f1 ?? 0, 3)}
                    </p>
                  )}
                </div>
              );
            })}
          </section>

          {/* Grafik batang berkelompok P@10 per query */}
          <section data-help-id="eval-query-chart" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-lg font-semibold">P@10 per Query (Q01–Q15)</h2>
                <p className="text-xs text-ink-muted">Klik baris query untuk melihat rincian Top-10 di bawah.</p>
              </div>
              <div className="flex flex-wrap gap-3 text-xs">
                <LegendDot color="bg-primary" label="BM25" />
                <LegendDot color="bg-b-FIN" label="VSM" />
                <LegendDot color="bg-b-SLS" label="Boolean" />
              </div>
            </div>

            <div className="mt-4 grid gap-2 sm:grid-cols-3 lg:grid-cols-5">
              {data.per_query.map((pq) => (
                <button
                  key={pq.query_id}
                  type="button"
                  onClick={() => setOpenQid(pq.query_id)}
                  className={`rounded-lg border p-3 text-left transition-colors ${
                    openQid === pq.query_id
                      ? "border-primary bg-surface-2"
                      : "border-line bg-surface hover:border-ink-muted"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-primary">{pq.query_id}</span>
                    <span className="font-mono text-[11px] text-ink-muted">{pq.relevant_count} rel</span>
                  </div>
                  <p className="mt-0.5 truncate text-xs font-medium">{pq.query}</p>
                  <div className="mt-2.5 space-y-1">
                    <MiniBar label="BM25" val={pq.metrics.bm25.p10} color="bg-primary" />
                    <MiniBar label="VSM" val={pq.metrics.vsm.p10} color="bg-b-FIN" />
                    <MiniBar label="Bool" val={pq.metrics.boolean.p10} color="bg-b-SLS" />
                  </div>
                </button>
              ))}
            </div>
          </section>

          {/* Tabel Ablasi Preprocessing & Pembobotan */}
          <section data-help-id="eval-ablation" className="mt-6 grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-base font-semibold">Ablasi Preprocessing (MAP)</h2>
              <p className="mt-0.5 text-xs text-ink-muted">
                Sel hijau lebih tinggi dari baseline P-FULL, merah lebih rendah.
              </p>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-line text-left text-ink-muted">
                      <th className="py-2 pr-2">Kode</th>
                      <th className="py-2 pr-2">Konfigurasi</th>
                      <th className="py-2 px-2 text-right">Kosakata</th>
                      <th className="py-2 px-2 text-right">VSM MAP</th>
                      <th className="py-2 pl-2 text-right">BM25 MAP</th>
                    </tr>
                  </thead>
                  <tbody className="font-mono tabular">
                    {data.preprocessing_ablation.map((row) => (
                      <tr key={row.code} className="border-t border-line">
                        <td className="py-1.5 pr-2 font-semibold">{row.code}</td>
                        <td className="py-1.5 pr-2 font-sans text-ink-muted">{row.label}</td>
                        <td className="py-1.5 px-2 text-right">{int(row.vocab_size)}</td>
                        <td className={`py-1.5 px-2 text-right ${deltaClass(row.vsm.map, preBaseVsm)}`}>
                          {num(row.vsm.map, 4)}
                        </td>
                        <td className={`py-1.5 pl-2 text-right ${deltaClass(row.bm25.map, preBaseBm25)}`}>
                          {num(row.bm25.map, 4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-line bg-surface p-5 shadow-paper">
              <h2 className="font-display text-base font-semibold">Ablasi Pembobotan VSM</h2>
              <p className="mt-0.5 text-xs text-ink-muted">
                Membandingkan varian TF (raw, log, biner) dan IDF (log, smooth) terhadap W-RAW.
              </p>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-line text-left text-ink-muted">
                      <th className="py-2 pr-2">Kode</th>
                      <th className="py-2 pr-2">Varian</th>
                      <th className="py-2 px-2 text-right">P@10</th>
                      <th className="py-2 px-2 text-right">MAP</th>
                      <th className="py-2 pl-2 text-right">nDCG@10</th>
                    </tr>
                  </thead>
                  <tbody className="font-mono tabular">
                    {data.weighting_ablation.map((row) => (
                      <tr key={row.code} className="border-t border-line">
                        <td className="py-1.5 pr-2 font-semibold">{row.code}</td>
                        <td className="py-1.5 pr-2 font-sans text-ink-muted">{row.label}</td>
                        <td className="py-1.5 px-2 text-right">{num(row.p10, 4)}</td>
                        <td className={`py-1.5 px-2 text-right ${deltaClass(row.map, weightBase)}`}>
                          {num(row.map, 4)}
                        </td>
                        <td className="py-1.5 pl-2 text-right">{num(row.ndcg10, 4)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Heatmap Grid BM25 */}
          <section data-help-id="eval-bm25-grid" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
            <h2 className="font-display text-base font-semibold">Heatmap Sensitivitas BM25 (MAP pada k1 × b)</h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Default aplikasi tetap k1 = 1,5 dan b = 0,75 untuk menghindari overfitting pada {data.n_queries} query uji.
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full max-w-xl text-xs font-mono tabular">
                <thead>
                  <tr className="text-ink-muted">
                    <th className="py-1.5 pr-3 text-left">k1 \ b</th>
                    {gridB.map((bVal) => (
                      <th key={bVal} className="px-3 py-1.5 text-center">
                        b = {bVal}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {gridK1.map((kVal) => (
                    <tr key={kVal} className="border-t border-line">
                      <td className="py-2 pr-3 font-semibold text-ink-muted">k1 = {kVal}</td>
                      {gridB.map((bVal) => {
                        const cell = data.bm25_grid.find((g) => g.k1 === kVal && g.b === bVal);
                        const val = cell?.map ?? 0;
                        const norm = gridMax > gridMin ? (val - gridMin) / (gridMax - gridMin) : 0.5;
                        const isDefault = kVal === 1.5 && bVal === 0.75;
                        return (
                          <td key={bVal} className="p-1 text-center">
                            <div
                              className={`rounded-md py-2 font-semibold ${
                                isDefault ? "ring-2 ring-primary" : ""
                              }`}
                              style={{
                                backgroundColor: `color-mix(in oklab, var(--primary) ${Math.round(12 + norm * 38)}%, var(--surface-2))`,
                              }}
                              title={`k1=${kVal}, b=${bVal}: MAP=${num(val, 4)}, P@10=${num(cell?.p10 ?? 0, 4)}`}
                            >
                              {num(val, 4)}
                            </div>
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* Rincian per query (Accordion) */}
          <section data-help-id="eval-details" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
            <h2 className="font-display text-lg font-semibold">Rincian Top-10 per Query</h2>
            <div className="mt-3 space-y-2">
              {data.per_query.map((pq) => {
                const isOpen = openQid === pq.query_id;
                return (
                  <div key={pq.query_id} className="rounded-lg border border-line">
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      onClick={() => setOpenQid(isOpen ? null : pq.query_id)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-surface-2/60"
                    >
                      <div className="flex flex-wrap items-center gap-2 text-sm">
                        <span className="font-mono font-bold text-primary">{pq.query_id}</span>
                        <span className="font-semibold">{pq.query}</span>
                        <span className="font-mono text-xs text-ink-muted">({pq.boolean_query})</span>
                      </div>
                      <div className="flex items-center gap-3 text-xs font-mono tabular text-ink-muted">
                        <span>VSM AP {num(pq.metrics.vsm.ap, 3)}</span>
                        <span>BM25 AP {num(pq.metrics.bm25.ap, 3)}</span>
                        <ChevronDown size={15} className={`transition-transform ${isOpen ? "rotate-180" : ""}`} />
                      </div>
                    </button>
                    {isOpen && (
                      <div className="grid gap-3 border-t border-line bg-surface-2/40 p-4 md:grid-cols-3">
                        {(["boolean", "vsm", "bm25"] as const).map((m) => (
                          <div key={m} className="min-w-0">
                            <div className="mb-2 flex items-center justify-between text-xs font-semibold uppercase text-ink-muted">
                              <span>{m}</span>
                              <span className="font-mono">P@10 {num(pq.metrics[m].p10, 2)}</span>
                            </div>
                            <ol className="space-y-1 text-xs">
                              {pq.top10[m].map((item, idx) => (
                                <li
                                  key={item.doc_id}
                                  className="flex items-center justify-between gap-2 rounded bg-surface px-2 py-1 ring-1 ring-line"
                                >
                                  <span className="min-w-0 truncate">
                                    <span className="mr-1.5 font-mono text-ink-muted">{idx + 1}.</span>
                                    <Link href={`/lowongan/${item.doc_id}`} className="font-mono text-primary hover:underline">
                                      {item.doc_id}
                                    </Link>{" "}
                                    {item.title}
                                  </span>
                                  <GradePill grade={item.grade} />
                                </li>
                              ))}
                            </ol>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>

          {/* Keterbatasan evaluasi */}
          <section className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
            <div className="flex items-start gap-3">
              <Info size={18} className="mt-0.5 shrink-0 text-primary" aria-hidden />
              <div className="text-xs leading-relaxed text-ink-muted">
                <h2 className="font-display text-base font-semibold text-ink">Keterbatasan Evaluasi</h2>
                <ul className="mt-2 list-disc space-y-1 pl-4">
                  <li>
                    <strong>Pool tidak lengkap:</strong> Dokumen di luar pool gabungan dianggap tidak relevan sehingga nilai Recall@10 cenderung optimistis.
                  </li>
                  <li>
                    <strong>Ukuran sampel query:</strong> Evaluasi memakai {data.n_queries} query uji; perbedaan kecil antar konfigurasi bersifat indikatif.
                  </li>
                  <li>
                    <strong>Sensitivitas relevansi:</strong> Dengan pemetaan longgar (grade &ge; 1), MAP VSM = {num(data.lenient_sensitivity.vsm.map, 4)} dan MAP BM25 = {num(data.lenient_sensitivity.bm25.map, 4)}.
                  </li>
                </ul>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

function MetricBox({ label, val, highlight = false }: { label: string; val: number; highlight?: boolean }) {
  return (
    <div className={`rounded-lg p-2.5 ring-1 ${highlight ? "bg-primary/10 ring-primary/30" : "bg-surface-2 ring-line"}`}>
      <div className="text-[11px] text-ink-muted">{label}</div>
      <div className={`mt-0.5 font-mono text-base font-bold tabular ${highlight ? "text-primary" : ""}`}>
        {num(val, 3)}
      </div>
    </div>
  );
}

function LegendDot({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-ink-muted">
      <span className={`h-2.5 w-2.5 rounded-sm ${color}`} aria-hidden />
      {label}
    </span>
  );
}

function MiniBar({ label, val, color }: { label: string; val: number; color: string }) {
  return (
    <div className="flex items-center gap-1.5 text-[10px]">
      <span className="w-7 font-mono text-ink-muted">{label}</span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-2">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.round(val * 100)}%` }} />
      </div>
      <span className="w-7 text-right font-mono tabular">{num(val, 2)}</span>
    </div>
  );
}

function GradePill({ grade }: { grade: number | null }) {
  if (grade === 2) {
    return <span className="shrink-0 rounded bg-success/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-success">2</span>;
  }
  if (grade === 1) {
    return <span className="shrink-0 rounded bg-warning-bg px-1.5 py-0.5 font-mono text-[10px] font-semibold text-warning">1</span>;
  }
  if (grade === 0) {
    return <span className="shrink-0 rounded bg-danger/10 px-1.5 py-0.5 font-mono text-[10px] text-danger">0</span>;
  }
  return <span className="shrink-0 font-mono text-[10px] text-ink-muted">-</span>;
}

function deltaClass(val: number, base: number): string {
  if (val > base + 1e-6) return "text-success font-semibold";
  if (val < base - 1e-6) return "text-danger font-semibold";
  return "";
}
