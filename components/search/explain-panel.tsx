"use client";

import { num } from "@/lib/format";
import type { Method, SearchResult } from "@/lib/types";

// Gradasi biru untuk segmen kontribusi per istilah (istilah terbesar paling pekat).
const SHADES = ["var(--primary)", "color-mix(in oklab, var(--primary) 70%, var(--surface))", "color-mix(in oklab, var(--primary) 45%, var(--surface))", "color-mix(in oklab, var(--primary) 28%, var(--surface))"];

export function ExplainPanel({ r, method }: { r: SearchResult; method: Method }) {
  const contrib = r.term_contrib ?? [];
  const total = r.score ?? 0;
  return (
    <section aria-labelledby="explain-title" className="rounded-xl border border-line bg-surface p-5 shadow-paper">
      <h2 id="explain-title" className="font-display text-base font-semibold">
        Kenapa {r.doc_id} di urutan {r.rank}?
      </h2>
      <p className="mt-1 text-sm text-ink-muted">
        {method === "vsm"
          ? "Skor cosine adalah jumlah kontribusi tiap istilah query: w(t,q)·w(t,d) / (‖q‖·‖d‖)."
          : "Skor BM25 adalah jumlah kontribusi tiap istilah: idf · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl))."}
      </p>

      <div className="mt-4 flex h-3 overflow-hidden rounded-full ring-1 ring-line" aria-hidden>
        {contrib.map((c, i) => (
          <div
            key={c.term}
            style={{ width: `${(c.value / (total || 1)) * 100}%`, background: SHADES[Math.min(i, SHADES.length - 1)] }}
          />
        ))}
      </div>

      <table className="mt-4 w-full text-sm">
        <caption className="sr-only">Kontribusi skor per istilah</caption>
        <thead>
          <tr className="text-left text-xs text-ink-muted">
            <th className="pb-2 font-medium">Istilah</th>
            <th className="pb-2 text-right font-medium">Kontribusi</th>
            <th className="pb-2 text-right font-medium">Porsi</th>
          </tr>
        </thead>
        <tbody className="font-mono tabular">
          {contrib.map((c, i) => (
            <tr key={c.term} className="border-t border-line">
              <td className="py-1.5">
                <span className="mr-2 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ background: SHADES[Math.min(i, SHADES.length - 1)] }} aria-hidden />
                {c.term}
              </td>
              <td className="py-1.5 text-right">{num(c.value, 4)}</td>
              <td className="py-1.5 text-right text-ink-muted">{num((c.value / (total || 1)) * 100, 1)}%</td>
            </tr>
          ))}
          <tr className="border-t-2 border-ink/70 font-semibold">
            <td className="py-1.5 font-sans">Total skor</td>
            <td className="py-1.5 text-right">{num(total, 4)}</td>
            <td />
          </tr>
        </tbody>
      </table>

      <p className="mt-3 text-xs text-ink-muted">
        Istilah query yang tidak muncul di lowongan ini tidak menyumbang skor. Istilah langka (IDF tinggi) menyumbang lebih
        besar daripada istilah umum.
      </p>
    </section>
  );
}
