"use client";

import { useQuery } from "@tanstack/react-query";
import { Check, CheckCircle2, Clipboard, Download, FlaskConical, Plus, X } from "lucide-react";
import { useMemo, useState } from "react";
import { ErrorState } from "@/components/states";
import { api } from "@/lib/api";
import { num } from "@/lib/format";
import type { ExplainBm25Response, ExplainVsmResponse } from "@/lib/types";
import { KatexFormula } from "./katex-formula";
import { buildMiniBm25Explain, buildMiniVsmExplain } from "./mini-fixture";

const DEFAULT_CORPUS_DOCS = ["JOB-0001", "JOB-0002", "JOB-0003"];

export function CalcView() {
  const [mode, setMode] = useState<"corpus" | "mini">("mini");
  const [tab, setTab] = useState<"vsm" | "bm25">("vsm");
  const [query, setQuery] = useState("admin gudang");
  const [docIds, setDocIds] = useState<string[]>(DEFAULT_CORPUS_DOCS);
  const [docInput, setDocInput] = useState("");
  const [k1, setK1] = useState(1.5);
  const [b, setB] = useState(0.75);
  const [copied, setCopied] = useState(false);
  const [showFormulas, setShowFormulas] = useState(true);

  const vsmQuery = useQuery({
    queryKey: ["explain", "vsm", query, docIds],
    queryFn: () => api.explainVsm(query, docIds),
    enabled: mode === "corpus" && tab === "vsm" && query.trim().length > 0 && docIds.length > 0,
  });

  const bm25Query = useQuery({
    queryKey: ["explain", "bm25", query, docIds, k1, b],
    queryFn: () => api.explainBm25(query, docIds, k1, b),
    enabled: mode === "corpus" && tab === "bm25" && query.trim().length > 0 && docIds.length > 0,
  });

  const miniVsm = useMemo(() => buildMiniVsmExplain(), []);
  const miniBm25 = useMemo(() => buildMiniBm25Explain(k1, b), [k1, b]);

  const vsmData: ExplainVsmResponse | undefined = mode === "mini" ? miniVsm : vsmQuery.data;
  const bm25Data: ExplainBm25Response | undefined = mode === "mini" ? miniBm25 : bm25Query.data;

  function addDocId() {
    const clean = docInput.trim().toUpperCase();
    if (!clean || docIds.includes(clean) || docIds.length >= 5) return;
    setMode("corpus");
    setDocIds([...docIds, clean]);
    setDocInput("");
  }

  function removeDocId(id: string) {
    if (docIds.length <= 1) return;
    setDocIds(docIds.filter((d) => d !== id));
  }

  function loadMiniExample() {
    setMode("mini");
    setQuery("admin gudang");
  }

  function loadCorpusPreset() {
    setMode("corpus");
    setQuery("admin gudang");
    setDocIds(DEFAULT_CORPUS_DOCS);
  }

  function buildMarkdownAndCsv(): { md: string; csv: string } {
    if (tab === "vsm" && vsmData) {
      const headers = ["Istilah", "df", "idf", "w_q", ...vsmData.docs.map((d) => `w(${d.doc_id})`)];
      const rows = vsmData.terms
        .filter((t) => t.in_query)
        .map((t) => [
          t.term,
          String(t.df),
          t.idf.toFixed(6),
          t.w_q.toFixed(6),
          ...vsmData.docs.map((d) => (d.weights[t.term] ?? 0).toFixed(6)),
        ]);
      const summary = [
        ["Cosine", "-", "-", "-", ...vsmData.docs.map((d) => d.cosine.toFixed(6))],
        ["Peringkat", "-", "-", "-", ...vsmData.docs.map((d) => String(d.rank))],
      ];
      const allRows = [headers, ...rows, ...summary];
      const csv = allRows.map((r) => r.join(",")).join("\n");
      const md = [
        `| ${headers.join(" | ")} |`,
        `| ${headers.map(() => "---").join(" | ")} |`,
        ...[...rows, ...summary].map((r) => `| ${r.join(" | ")} |`),
      ].join("\n");
      return { md, csv };
    }
    if (tab === "bm25" && bm25Data) {
      const headers = ["Dokumen", "Panjang |d|", "length_norm", "Skor BM25", "Peringkat"];
      const rows = bm25Data.docs.map((d) => [
        d.doc_id,
        String(d.length),
        d.length_norm.toFixed(6),
        d.score.toFixed(6),
        String(d.rank),
      ]);
      const csv = [headers, ...rows].map((r) => r.join(",")).join("\n");
      const md = [
        `| ${headers.join(" | ")} |`,
        `| ${headers.map(() => "---").join(" | ")} |`,
        ...rows.map((r) => `| ${r.join(" | ")} |`),
      ].join("\n");
      return { md, csv };
    }
    return { md: "", csv: "" };
  }

  function downloadCsv() {
    const { csv } = buildMarkdownAndCsv();
    if (!csv) return;
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `hitung-manual-${tab}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function copyMarkdown() {
    const { md } = buildMarkdownAndCsv();
    if (!md) return;
    await navigator.clipboard.writeText(md);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const activeError = mode === "corpus" ? (tab === "vsm" ? vsmQuery.error : bm25Query.error) : null;
  const activeDocs = tab === "vsm" ? vsmData?.docs : bm25Data?.docs;
  const allMatchEngine = activeDocs ? activeDocs.every((d) => d.matches_engine) : false;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-xs uppercase tracking-wider text-primary">Hitung Manual</p>
          <h1 className="mt-1 font-display text-3xl font-bold tracking-tight">
            Lembar Kerja TF-IDF &amp; BM25
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-ink-muted">
            Telusuri setiap angka mulai dari DF, IDF, bobot istilah, dot product, norma vektor, hingga skor akhir untuk validasi laporan.
          </p>
        </div>

        <div data-help-id="calc-mode" className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={loadMiniExample}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium ring-1 transition-colors ${
              mode === "mini"
                ? "bg-primary text-primary-ink ring-primary"
                : "bg-surface text-ink ring-line hover:ring-ink-muted"
            }`}
          >
            <FlaskConical size={15} aria-hidden /> Muat contoh mini (D1–D3)
          </button>
          <button
            type="button"
            onClick={loadCorpusPreset}
            className={`rounded-lg px-3 py-2 text-sm font-medium ring-1 transition-colors ${
              mode === "corpus"
                ? "bg-primary text-primary-ink ring-primary"
                : "bg-surface text-ink ring-line hover:ring-ink-muted"
            }`}
          >
            Pakai dokumen korpus
          </button>
        </div>
      </div>

      {/* Kontrol query & dokumen */}
      <section data-help-id="calc-controls" className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-paper">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label htmlFor="calc-query" className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Query
            </label>
            <input
              id="calc-query"
              type="text"
              value={query}
              disabled={mode === "mini"}
              onChange={(e) => setQuery(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-line bg-bg/60 px-3 py-2 font-mono text-sm focus:border-primary focus:outline-none disabled:opacity-65"
            />
            {mode === "mini" && (
              <p className="mt-1 text-xs text-ink-muted">
                Fixture validasi PRD §7 (N = 3 dokumen: D1, D2, D3). Klik &ldquo;Pakai dokumen korpus&rdquo; untuk query bebas.
              </p>
            )}
          </div>

          <div>
            <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Dokumen (1–5)
            </span>
            {mode === "mini" ? (
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {["D1", "D2", "D3"].map((id) => (
                  <span key={id} className="rounded-md bg-surface-2 px-2.5 py-1 font-mono text-xs ring-1 ring-line">
                    {id}
                  </span>
                ))}
              </div>
            ) : (
              <div className="mt-1.5 flex flex-wrap items-center gap-2">
                {docIds.map((id) => (
                  <span
                    key={id}
                    className="inline-flex items-center gap-1 rounded-md bg-surface-2 px-2.5 py-1 font-mono text-xs ring-1 ring-line"
                  >
                    {id}
                    {docIds.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeDocId(id)}
                        aria-label={`Hapus ${id}`}
                        className="text-ink-muted hover:text-danger"
                      >
                        <X size={12} />
                      </button>
                    )}
                  </span>
                ))}
                {docIds.length < 5 && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      addDocId();
                    }}
                    className="inline-flex items-center gap-1"
                  >
                    <input
                      type="text"
                      value={docInput}
                      onChange={(e) => setDocInput(e.target.value)}
                      placeholder="JOB-0123"
                      aria-label="Tambah ID dokumen"
                      className="w-28 rounded-md border border-line bg-bg/60 px-2 py-1 font-mono text-xs focus:border-primary focus:outline-none"
                    />
                    <button
                      type="submit"
                      className="inline-flex items-center gap-1 rounded-md bg-surface-2 px-2 py-1 text-xs font-medium ring-1 ring-line hover:ring-ink-muted"
                    >
                      <Plus size={12} aria-hidden /> Tambah
                    </button>
                  </form>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Tab model + aksi ekspor */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
          <div data-help-id="calc-model-tabs" className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setTab("vsm")}
              className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition-colors ${
                tab === "vsm" ? "bg-primary text-primary-ink" : "bg-surface-2 text-ink-muted hover:text-ink"
              }`}
            >
              VSM (TF-IDF + Cosine)
            </button>
            <button
              data-help-id="calc-bm25-tab"
              type="button"
              onClick={() => setTab("bm25")}
              className={`rounded-lg px-4 py-1.5 text-sm font-semibold transition-colors ${
                tab === "bm25" ? "bg-primary text-primary-ink" : "bg-surface-2 text-ink-muted hover:text-ink"
              }`}
            >
              Okapi BM25
            </button>
            <label className="ml-2 inline-flex cursor-pointer items-center gap-1.5 text-xs text-ink-muted">
              <input
                type="checkbox"
                checked={showFormulas}
                onChange={(e) => setShowFormulas(e.target.checked)}
                className="accent-primary"
              />
              Tampilkan rumus LaTeX
            </label>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {allMatchEngine && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-success/12 px-3 py-1 text-xs font-medium text-success ring-1 ring-success/30">
                <CheckCircle2 size={14} aria-hidden />
                Cocok dengan skor mesin pencari (selisih 0,000000)
              </span>
            )}
            <button
              type="button"
              onClick={downloadCsv}
              className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface-2 px-3 py-1.5 text-xs font-medium hover:border-ink-muted"
            >
              <Download size={13} aria-hidden /> Unduh CSV
            </button>
            <button
              type="button"
              onClick={copyMarkdown}
              className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface-2 px-3 py-1.5 text-xs font-medium hover:border-ink-muted"
            >
              {copied ? <Check size={13} aria-hidden /> : <Clipboard size={13} aria-hidden />}
              {copied ? "Tersalin!" : "Salin tabel Markdown"}
            </button>
          </div>
        </div>
      </section>

      {activeError && (
        <div className="mt-6">
          <ErrorState title="Gagal menghitung rincian" message={activeError.message} />
        </div>
      )}

      {/* TAB VSM */}
      {tab === "vsm" && vsmData && (
        <div className="mt-6 space-y-6">
          {showFormulas && (
            <div className="rounded-xl border border-line bg-surface p-4 text-sm shadow-paper">
              <div className="grid gap-3 md:grid-cols-3">
                <div>
                  <span className="text-xs font-medium text-ink-muted">1. Bobot IDF</span>
                  <KatexFormula tex="\mathrm{idf}(t) = \log_{10}\!\left(\frac{N}{\mathrm{df}(t)}\right)" display />
                </div>
                <div>
                  <span className="text-xs font-medium text-ink-muted">2. Bobot TF-IDF</span>
                  <KatexFormula tex="w(t, d) = \mathrm{tf}(t, d) \times \mathrm{idf}(t)" display />
                </div>
                <div>
                  <span className="text-xs font-medium text-ink-muted">3. Cosine Similarity</span>
                  <KatexFormula tex="\cos(q, d) = \frac{\sum_t w(t,q)\cdot w(t,d)}{\|q\|\cdot \|d\|}" display />
                </div>
              </div>
            </div>
          )}

          {/* Tabel 1 & 2: DF, IDF, TF, Bobot */}
          <section data-help-id="calc-explanation" className="rounded-xl border border-line bg-surface p-5 shadow-paper">
            <h2 className="font-display text-lg font-semibold">
              1. DF, IDF, dan Matriks Bobot TF-IDF (N = {vsmData.N})
            </h2>
            <p className="mt-1 text-xs text-ink-muted">
              Istilah query disorot. Sel bernilai nol dibuat redup agar bobot aktif mudah dibaca.
            </p>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-line text-left text-xs text-ink-muted">
                    <th className="py-2 pr-3 font-medium">Istilah</th>
                    <th className="py-2 px-2 text-right font-medium">df</th>
                    <th className="py-2 px-2 text-right font-medium">idf</th>
                    <th className="py-2 px-2 text-right font-medium">tf(q)</th>
                    <th className="py-2 px-2 text-right font-medium">w(q)</th>
                    {vsmData.docs.map((d) => (
                      <th key={d.doc_id} className="py-2 pl-3 text-right font-mono font-medium">
                        {d.doc_id} (tf | w)
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="font-mono tabular">
                  {vsmData.terms.slice(0, 25).map((t) => (
                    <tr
                      key={t.term}
                      className={`border-t border-line ${t.in_query ? "bg-marker/25 font-medium" : ""}`}
                    >
                      <td className="py-1.5 pr-3">
                        {t.term}
                        {t.in_query && (
                          <span className="ml-1.5 rounded bg-marker px-1 text-[10px] font-sans font-semibold text-marker-ink">
                            query
                          </span>
                        )}
                      </td>
                      <td className="py-1.5 px-2 text-right">{t.df}</td>
                      <td className="py-1.5 px-2 text-right">{num(t.idf, 6)}</td>
                      <td className={`py-1.5 px-2 text-right ${t.tf_q === 0 ? "text-ink-muted/40" : ""}`}>
                        {t.tf_q}
                      </td>
                      <td className={`py-1.5 px-2 text-right ${t.w_q === 0 ? "text-ink-muted/40" : ""}`}>
                        {num(t.w_q, 6)}
                      </td>
                      {vsmData.docs.map((d) => {
                        const tfVal = d.tf[t.term] ?? 0;
                        const wVal = d.weights[t.term] ?? 0;
                        return (
                          <td
                            key={d.doc_id}
                            className={`py-1.5 pl-3 text-right ${tfVal === 0 ? "text-ink-muted/35" : ""}`}
                          >
                            {tfVal} | {num(wVal, 4)}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
              {vsmData.terms.length > 25 && (
                <p className="mt-2 text-xs text-ink-muted">
                  Menampilkan 25 istilah pertama dari {vsmData.terms.length} istilah (semua istilah query tampil di atas).
                </p>
              )}
            </div>
          </section>

          {/* Tabel 3: Dot product, Norma, Cosine */}
          <section className="rounded-xl border border-line bg-surface p-5 shadow-paper">
            <h2 className="font-display text-lg font-semibold">
              2. Dot Product, Norma Vektor, dan Cosine Similarity
            </h2>
            <p className="mt-1 font-mono text-xs text-ink-muted">
              Norma query ‖q‖ = {num(vsmData.norm_q, 6)}
            </p>
            <div className="mt-4 space-y-3">
              {[...vsmData.docs]
                .sort((a, b2) => a.rank - b2.rank)
                .map((d) => (
                  <div key={d.doc_id} className="rounded-lg border border-line bg-surface-2/60 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <span className="mr-2 rounded bg-primary px-2 py-0.5 font-mono text-xs font-semibold text-primary-ink">
                          #{d.rank}
                        </span>
                        <span className="font-mono text-sm font-semibold">{d.doc_id}</span>
                        <span className="ml-2 text-sm text-ink-muted">{d.title}</span>
                      </div>
                      <div className="font-mono text-base font-bold tabular text-primary">
                        cos = {num(d.cosine, 6)}
                      </div>
                    </div>
                    <div className="mt-2 grid gap-2 text-xs font-mono tabular sm:grid-cols-2">
                      <div>
                        <span className="font-sans text-ink-muted">Dot product q·d: </span>
                        {d.dot_formula}
                      </div>
                      <div>
                        <span className="font-sans text-ink-muted">Cosine: </span>
                        {d.formula}
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </section>
        </div>
      )}

      {/* TAB BM25 */}
      {tab === "bm25" && bm25Data && (
        <div className="mt-6 space-y-6">
          {/* Slider k1 & b */}
          <section data-help-id="calc-bm25-parameters" className="rounded-xl border border-line bg-surface p-5 shadow-paper">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="font-display text-base font-semibold">Parameter BM25</h2>
                <p className="text-xs text-ink-muted">
                  Geser k1 (saturasi TF) dan b (normalisasi panjang dokumen; avgdl = {num(bm25Data.avgdl, 2)}).
                </p>
              </div>
              <div className="flex flex-wrap gap-6">
                <label className="flex flex-col text-xs">
                  <span className="font-mono font-semibold">k1 = {k1.toFixed(2)}</span>
                  <input
                    type="range"
                    min={0.5}
                    max={3.0}
                    step={0.1}
                    value={k1}
                    onChange={(e) => setK1(Number(e.target.value))}
                    className="mt-1 w-36 accent-primary"
                  />
                </label>
                <label className="flex flex-col text-xs">
                  <span className="font-mono font-semibold">b = {b.toFixed(2)}</span>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={b}
                    onChange={(e) => setB(Number(e.target.value))}
                    className="mt-1 w-36 accent-primary"
                  />
                </label>
              </div>
            </div>
            {showFormulas && (
              <div className="mt-4 border-t border-line pt-3">
                <KatexFormula
                  tex="\mathrm{score}(q, d) = \sum_{t \in q} \mathrm{idf}_{\mathrm{BM25}}(t) \cdot \frac{\mathrm{tf}(t,d)\,(k_1 + 1)}{\mathrm{tf}(t,d) + k_1\left(1 - b + b \cdot \frac{|d|}{\mathrm{avgdl}}\right)}"
                  display
                />
              </div>
            )}
          </section>

          {/* Rincian per dokumen */}
          <section className="space-y-4">
            {[...bm25Data.docs]
              .sort((a, b2) => a.rank - b2.rank)
              .map((d) => (
                <div key={d.doc_id} className="rounded-xl border border-line bg-surface p-5 shadow-paper">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="mr-2 rounded bg-primary px-2 py-0.5 font-mono text-xs font-semibold text-primary-ink">
                        #{d.rank}
                      </span>
                      <span className="font-mono text-sm font-semibold">{d.doc_id}</span>
                      <span className="ml-2 text-sm text-ink-muted">{d.title}</span>
                    </div>
                    <div className="font-mono text-base font-bold tabular text-primary">
                      BM25 = {num(d.score, 6)}
                    </div>
                  </div>
                  <p className="mt-1 font-mono text-xs text-ink-muted">
                    |d| = {d.length} · |d|/avgdl = {num(d.length_ratio, 4)} · k1·(1−b+b·|d|/avgdl) = {num(d.length_norm, 6)}
                  </p>
                  <div className="mt-3 overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-line text-left text-ink-muted">
                          <th className="py-1.5 pr-3">Istilah</th>
                          <th className="py-1.5 px-2 text-right">tf</th>
                          <th className="py-1.5 px-2 text-right">idf_bm25</th>
                          <th className="py-1.5 px-2 text-right">tf·(k1+1)</th>
                          <th className="py-1.5 px-2 text-right">Penyebut</th>
                          <th className="py-1.5 pl-2 text-right">Kontribusi</th>
                        </tr>
                      </thead>
                      <tbody className="font-mono tabular">
                        {d.terms.map((row) => (
                          <tr key={row.term} className="border-t border-line">
                            <td className="py-1.5 pr-3 font-semibold">{row.term}</td>
                            <td className="py-1.5 px-2 text-right">{row.tf}</td>
                            <td className="py-1.5 px-2 text-right">{num(row.idf, 6)}</td>
                            <td className="py-1.5 px-2 text-right">{num(row.numerator, 2)}</td>
                            <td className="py-1.5 px-2 text-right">{num(row.denominator, 6)}</td>
                            <td className="py-1.5 pl-2 text-right font-semibold">{num(row.contribution, 6)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}
          </section>
        </div>
      )}
    </div>
  );
}
