// Komponen kecil untuk kartu hasil: chip bidang, bar skor, badge relevansi.
import { bidangColor } from "@/lib/bidang";
import { num } from "@/lib/format";
import type { SearchResult } from "@/lib/types";

export function BidangChip({ code, label }: { code: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-muted">
      <span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: bidangColor(code) }} aria-hidden />
      {label}
    </span>
  );
}

/** Bar skor. `max` = skor tertinggi di daftar (BM25 tidak ternormalisasi 0–1). */
export function ScoreBar({ score, max, method }: { score: number; max: number; method: string }) {
  const pct = Math.max(3, Math.min(100, (score / (max || 1)) * 100));
  return (
    <div className="flex items-center gap-3">
      <div
        className="h-2 w-28 overflow-hidden rounded-full bg-surface-2 ring-1 ring-line sm:w-36"
        role="meter"
        aria-valuemin={0}
        aria-valuemax={method === "vsm" ? 1 : max}
        aria-valuenow={score}
        aria-label={`Skor ${method.toUpperCase()}`}
      >
        <div className="h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${pct}%` }} />
      </div>
      <span className="font-mono text-sm tabular text-ink">{num(score, 4)}</span>
    </div>
  );
}

export function RelevanceBadge({ relevance }: { relevance: SearchResult["relevance"] }) {
  if (!relevance) return null;
  const map = {
    2: { text: "Relevan", cls: "bg-success/12 text-success ring-success/30" },
    1: { text: "Sebagian relevan", cls: "bg-warning-bg text-warning ring-warning/30" },
    0: { text: "Tidak relevan", cls: "bg-danger/10 text-danger ring-danger/30" },
  } as const;
  const m = map[relevance.grade as 0 | 1 | 2] ?? map[0];
  return (
    <span
      className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ${m.cls}`}
      title={relevance.verified ? "Penilaian relevansi terverifikasi" : "Label draf, belum diverifikasi anotator"}
    >
      {m.text}
      {!relevance.verified && " (draf)"}
    </span>
  );
}
