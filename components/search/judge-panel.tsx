"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { num } from "@/lib/format";

interface Props {
  ranked: string[];
  judgments: Record<string, number>;
  onReset: () => void;
}

/** Mode Penilaian: P@5, P@10, AP, nDCG dihitung langsung oleh fungsi yang sama dengan laporan. */
export function JudgePanel({ ranked, judgments, onReset }: Props) {
  const judged = Object.keys(judgments).length;
  const metrics = useQuery({
    queryKey: ["metrics", ranked, judgments],
    queryFn: () => api.metrics(ranked, judgments),
    enabled: judged > 0,
    placeholderData: (prev) => prev,
  });
  const m = metrics.data;

  return (
    <section aria-labelledby="judge-title" className="rounded-xl border-2 border-dashed border-primary/50 bg-surface p-5">
      <h2 id="judge-title" className="font-display text-base font-semibold">
        Mode Penilaian
      </h2>
      <p className="mt-1 text-sm text-ink-muted">
        Tandai setiap hasil sebagai relevan atau tidak. Metriknya dihitung ulang setiap kali kamu menandai.
      </p>

      {judged === 0 ? (
        <p className="mt-4 rounded-lg bg-surface-2 p-3 text-sm text-ink-muted">Belum ada hasil yang ditandai.</p>
      ) : (
        <dl className="mt-4 grid grid-cols-2 gap-3" aria-live="polite">
          {[
            { label: "P@5", value: m?.p_at["5"], formula: m?.formulas["P@5"] },
            { label: "P@10", value: m?.p_at["10"], formula: m?.formulas["P@10"] },
            { label: "Average Precision", value: m?.ap },
            { label: "nDCG@10", value: m?.ndcg_at_10 },
          ].map((x) => (
            <div key={x.label} className="rounded-lg bg-surface-2 p-3">
              <dt className="text-xs text-ink-muted">{x.label}</dt>
              <dd className="font-mono text-xl font-medium tabular">{x.value == null ? "…" : num(x.value, 2)}</dd>
              {x.formula && <dd className="font-mono text-xs text-ink-muted">{x.formula.replace(/(\d),(\d{2})\d+/, "$1,$2")}</dd>}
            </div>
          ))}
        </dl>
      )}

      <div className="mt-4 flex items-center justify-between text-xs text-ink-muted">
        <span className="tabular">
          {judged} dari {ranked.length} hasil ditandai
          {m && m.unjudged_in_topk > 0 ? `, ${m.unjudged_in_topk} belum` : ""}
        </span>
        {judged > 0 && (
          <button type="button" onClick={onReset} className="font-medium text-primary hover:underline">
            Hapus tanda
          </button>
        )}
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Hasil yang belum ditandai dihitung sebagai tidak relevan. Recall tidak ditampilkan karena jumlah lowongan relevan di
        seluruh korpus tidak diketahui dari penilaian ini.
      </p>
    </section>
  );
}
