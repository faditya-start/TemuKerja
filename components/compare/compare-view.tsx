"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, GitCompare, Search } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { BidangChip } from "@/components/search/bits";
import { ErrorState, ResultSkeleton } from "@/components/states";
import { api } from "@/lib/api";
import { int, METHOD_LABEL, num } from "@/lib/format";
import type { CompareMethodError, Method, SearchResponse, TopK } from "@/lib/types";

const PRESETS = [
  { label: "admin gudang", q: "admin gudang", bq: "admin AND gudang" },
  { label: "barista part time", q: "barista part time", bq: "barista AND parttime" },
  { label: "kurir motor NOT malam", q: "kurir motor", bq: "kurir AND motor AND NOT malam" },
  { label: "customer service online shop", q: "customer service online shop", bq: "customerservice AND onlineshop" },
];

function isMethodError(x: SearchResponse | CompareMethodError): x is CompareMethodError {
  return "error" in x;
}

export function CompareView() {
  const [query, setQuery] = useState("admin gudang");
  const [booleanQuery, setBooleanQuery] = useState("admin AND gudang");
  const [useCustomBool, setUseCustomBool] = useState(true);
  const [submitted, setSubmitted] = useState({ q: "admin gudang", bq: "admin AND gudang", custom: true });
  const [k, setK] = useState<TopK>(10);
  const [hoveredDoc, setHoveredDoc] = useState<string | null>(null);
  const [mobileTab, setMobileTab] = useState<Method>("vsm");

  const cmp = useQuery({
    queryKey: ["compare", submitted.q, k, submitted.custom ? submitted.bq : ""],
    queryFn: () => api.compare(submitted.q, k, submitted.custom ? submitted.bq : undefined),
    enabled: submitted.q.trim().length > 0,
  });

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setSubmitted({ q: query.trim(), bq: booleanQuery.trim(), custom: useCustomBool });
  }

  const data = cmp.data;

  // Hitung rincian irisan untuk diagram Venn & insight keterbatasan Boolean.
  const boolRes = data && !isMethodError(data.methods.boolean) ? data.methods.boolean : null;
  const vsmRes = data && !isMethodError(data.methods.vsm) ? data.methods.vsm : null;

  const vsmOnlyMissingFromBool =
    data && vsmRes && boolRes
      ? vsmRes.results.filter((r) => !boolRes.results.some((b) => b.doc_id === r.doc_id)).length
      : 0;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div>
        <p className="font-mono text-xs uppercase tracking-wider text-primary">Bandingkan Model</p>
        <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
          Boolean vs VSM vs Okapi BM25
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-ink-muted">
          Arahkan kursor ke salah satu lowongan untuk melihat posisinya di model lain. Diagram Venn merangkum irisan Top-{k}.
        </p>
      </div>

      {/* Form pencarian */}
      <form data-help-id="compare-query" onSubmit={onSubmit} className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted" aria-hidden />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Query bebas untuk VSM & BM25..."
              aria-label="Query bebas"
              className="w-full rounded-lg border border-line bg-bg/60 py-2.5 pl-9 pr-3 text-sm focus:border-primary focus:outline-none"
            />
          </div>
          <select
            value={k}
            onChange={(e) => setK(Number(e.target.value) as TopK)}
            aria-label="Jumlah hasil Top-k"
            className="rounded-lg border border-line bg-surface-2 px-3 py-2 text-sm font-medium"
          >
            <option value={5}>Top-5</option>
            <option value={10}>Top-10</option>
            <option value={20}>Top-20</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-primary-ink hover:opacity-95"
          >
            <GitCompare size={16} aria-hidden /> Bandingkan
          </button>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-3">
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium">
            <input
              type="checkbox"
              checked={useCustomBool}
              onChange={(e) => setUseCustomBool(e.target.checked)}
              className="accent-primary"
            />
            Pakai query Boolean setara:
          </label>
          {useCustomBool && (
            <input
              type="text"
              value={booleanQuery}
              onChange={(e) => setBooleanQuery(e.target.value)}
              placeholder="mis. admin AND gudang"
              aria-label="Query Boolean setara"
              className="min-w-[220px] flex-1 rounded-md border border-line bg-bg/60 px-2.5 py-1 font-mono text-xs focus:border-primary focus:outline-none"
            />
          )}
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
          <span className="text-ink-muted">Contoh:</span>
          {PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => {
                setQuery(p.q);
                setBooleanQuery(p.bq);
                setUseCustomBool(true);
                setSubmitted({ q: p.q, bq: p.bq, custom: true });
              }}
              className="rounded-md bg-surface-2 px-2.5 py-1 text-ink-muted ring-1 ring-line hover:text-ink"
            >
              {p.label}
            </button>
          ))}
        </div>
      </form>

      {cmp.isPending && (
        <div className="mt-6">
          <ResultSkeleton count={3} />
        </div>
      )}

      {cmp.isError && (
        <div className="mt-6">
          <ErrorState title="Gagal membandingkan model" message={cmp.error.message} onRetry={() => cmp.refetch()} />
        </div>
      )}

      {data && (
        <>
          {/* Ringkasan Venn & Kendall tau */}
          <section className="mt-6 grid gap-4 md:grid-cols-3">
            <div data-help-id="compare-overlap" className="rounded-xl border border-line bg-surface p-5 shadow-paper md:col-span-2">
              <h2 className="font-display text-base font-semibold">Irisan Hasil Top-{data.k}</h2>
              <div className="mt-3 flex flex-col items-center gap-4 sm:flex-row">
                <VennSvg data={data} />
                <dl className="grid flex-1 grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-surface-2 p-2.5 ring-1 ring-line">
                    <dt className="text-ink-muted">Muncul di ketiganya</dt>
                    <dd className="mt-0.5 font-mono text-lg font-bold tabular">{data.overlap.all.length}</dd>
                  </div>
                  <div className="rounded-lg bg-surface-2 p-2.5 ring-1 ring-line">
                    <dt className="text-ink-muted">Irisan VSM &amp; BM25</dt>
                    <dd className="mt-0.5 font-mono text-lg font-bold tabular">{data.overlap.vsm_bm25.length}</dd>
                  </div>
                  <div className="rounded-lg bg-surface-2 p-2.5 ring-1 ring-line">
                    <dt className="text-ink-muted">Unik Boolean</dt>
                    <dd className="mt-0.5 font-mono text-lg font-bold tabular">{data.overlap.only.boolean.length}</dd>
                  </div>
                  <div className="rounded-lg bg-surface-2 p-2.5 ring-1 ring-line">
                    <dt className="text-ink-muted">Unik VSM / BM25</dt>
                    <dd className="mt-0.5 font-mono text-lg font-bold tabular">
                      {data.overlap.only.vsm.length} / {data.overlap.only.bm25.length}
                    </dd>
                  </div>
                </dl>
              </div>
            </div>

            <div data-help-id="compare-correlation" className="flex flex-col justify-between rounded-xl border border-line bg-surface p-5 shadow-paper">
              <div>
                <h2 className="font-display text-base font-semibold">Korelasi Peringkat</h2>
                <p className="mt-1 text-xs text-ink-muted">
                  Kendall &tau; antara urutan VSM dan BM25 pada dokumen yang muncul di kedua daftar.
                </p>
              </div>
              <div className="my-3 font-mono text-4xl font-bold tabular text-primary">
                {data.kendall_tau_vsm_bm25 !== null ? num(data.kendall_tau_vsm_bm25, 3) : "—"}
              </div>
              <p className="text-xs text-ink-muted">
                +1,000 berarti urutan identik; nilai lebih rendah menunjukkan perbedaan efek saturasi TF dan panjang dokumen.
              </p>
            </div>
          </section>

          {/* Tab mobile (<768px) */}
          <div className="mt-6 flex gap-1 md:hidden">
            {(["boolean", "vsm", "bm25"] as Method[]).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMobileTab(m)}
                className={`flex-1 rounded-lg py-2 text-xs font-semibold ${
                  mobileTab === m ? "bg-primary text-primary-ink" : "bg-surface text-ink-muted ring-1 ring-line"
                }`}
              >
                {METHOD_LABEL[m]}
              </button>
            ))}
          </div>

          {/* Tiga kolom berdampingan */}
          <section data-help-id="compare-results" className="mt-4 grid gap-4 md:grid-cols-3">
            {(["boolean", "vsm", "bm25"] as Method[]).map((m) => {
              const res = data.methods[m];
              const hiddenOnMobile = mobileTab !== m ? "hidden md:block" : "block";
              return (
                <div key={m} className={`${hiddenOnMobile} rounded-xl border border-line bg-surface p-4 shadow-paper`}>
                  <div className="flex items-center justify-between border-b border-line pb-3">
                    <h3 className="font-display text-base font-semibold">{METHOD_LABEL[m]}</h3>
                    {!isMethodError(res) && (
                      <span className="font-mono text-xs text-ink-muted">
                        {int(res.total_matches)} cocok · {res.took_ms} ms
                      </span>
                    )}
                  </div>

                  {isMethodError(res) ? (
                    <p className="mt-4 rounded-lg bg-danger/10 p-3 text-xs text-danger">{res.error.message}</p>
                  ) : res.results.length === 0 ? (
                    <p className="mt-4 rounded-lg bg-surface-2 p-3 text-xs text-ink-muted">
                      Tidak ada dokumen yang cocok.
                    </p>
                  ) : (
                    <ul className="mt-3 space-y-2.5">
                      {res.results.map((r) => {
                        const isHovered = hoveredDoc === r.doc_id;
                        return (
                          <li
                            key={r.doc_id}
                            onMouseEnter={() => setHoveredDoc(r.doc_id)}
                            onMouseLeave={() => setHoveredDoc(null)}
                            className={`rounded-lg border p-3 transition-colors ${
                              isHovered
                                ? "border-primary bg-marker/35"
                                : "border-line bg-surface-2/50 hover:border-ink-muted"
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div className="flex items-center gap-1.5">
                                <span className="font-mono text-xs font-bold text-primary">#{r.rank}</span>
                                <Link
                                  href={`/lowongan/${r.doc_id}`}
                                  className="font-mono text-xs font-medium text-ink-muted hover:underline"
                                >
                                  {r.doc_id}
                                </Link>
                              </div>
                              <span className="font-mono text-xs font-semibold tabular">
                                {r.score !== null ? num(r.score, 4) : "tanpa skor"}
                              </span>
                            </div>
                            <p className="mt-1 line-clamp-2 text-sm font-medium leading-snug">{r.title}</p>
                            <div className="mt-1.5 flex items-center justify-between gap-2 text-xs text-ink-muted">
                              <span className="truncate">{r.company}</span>
                              <BidangChip code={r.bidang} label={r.bidang} />
                            </div>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </div>
              );
            })}
          </section>

          {/* Keterbatasan Boolean yang terlihat di query ini (PRD §12.4.3) */}
          <section className="mt-6 rounded-xl border border-warning/40 bg-warning-bg/50 p-5">
            <div className="flex items-start gap-3">
              <AlertTriangle size={18} className="mt-0.5 shrink-0 text-warning" aria-hidden />
              <div className="text-sm">
                <h2 className="font-display text-base font-semibold">
                  Keterbatasan Boolean yang Terlihat di Query Ini
                </h2>
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-ink-muted">
                  <li>
                    <strong>Tanpa peringkat:</strong>{" "}
                    {boolRes
                      ? `${int(boolRes.total_matches)} dokumen cocok di Boolean dan hanya diurutkan berdasarkan doc_id naik, bukan relevansi.`
                      : "Boolean hanya mengembalikan himpunan ya/tidak."}
                  </li>
                  <li>
                    <strong>Tidak ada kecocokan sebagian:</strong>{" "}
                    {vsmOnlyMissingFromBool > 0
                      ? `${vsmOnlyMissingFromBool} dokumen di Top-${data.k} VSM tidak muncul di Top-${data.k} Boolean karena tidak memenuhi seluruh syarat AND secara kaku.`
                      : "Jika salah satu kata tidak muncul persis, dokumen langsung gugur."}
                  </li>
                  <li>
                    <strong>Sensitif terhadap NOT / ejaan:</strong> Satu kata yang terlewat atau muncul di konteks negatif (&ldquo;tidak perlu shift malam&rdquo;) dapat membuang lowongan relevan.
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

function VennSvg({ data }: { data: { overlap: { all: string[]; vsm_bm25: string[]; boolean_vsm: string[]; boolean_bm25: string[]; only: Record<Method, string[]> } } }) {
  const { overlap } = data;
  return (
    <svg viewBox="0 0 240 165" className="h-40 w-56 shrink-0" role="img" aria-label="Diagram Venn irisan hasil Boolean, VSM, dan BM25">
      <circle cx="85" cy="65" r="48" fill="var(--b-SLS)" fillOpacity="0.18" stroke="var(--b-SLS)" strokeWidth="1.5" />
      <circle cx="155" cy="65" r="48" fill="var(--primary)" fillOpacity="0.18" stroke="var(--primary)" strokeWidth="1.5" />
      <circle cx="120" cy="112" r="48" fill="var(--success)" fillOpacity="0.18" stroke="var(--success)" strokeWidth="1.5" />

      <text x="52" y="34" fontSize="10" fill="currentColor" fontWeight="600">Boolean</text>
      <text x="165" y="34" fontSize="10" fill="currentColor" fontWeight="600">VSM</text>
      <text x="106" y="154" fontSize="10" fill="currentColor" fontWeight="600">BM25</text>

      <text x="64" y="65" fontSize="12" fontWeight="700" textAnchor="middle" fill="currentColor">{overlap.only.boolean.length}</text>
      <text x="176" y="65" fontSize="12" fontWeight="700" textAnchor="middle" fill="currentColor">{overlap.only.vsm.length}</text>
      <text x="120" y="132" fontSize="12" fontWeight="700" textAnchor="middle" fill="currentColor">{overlap.only.bm25.length}</text>
      <text x="120" y="84" fontSize="13" fontWeight="700" textAnchor="middle" fill="currentColor">{overlap.all.length}</text>
    </svg>
  );
}
