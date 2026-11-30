"use client";

import { Briefcase, Check, GraduationCap, MapPin, Wallet, X } from "lucide-react";
import Link from "next/link";
import { bidangColor } from "@/lib/bidang";
import { educationLabel, jobTypeLabel, postedAgo, TIE_RULE } from "@/lib/format";
import type { Method, SearchResult } from "@/lib/types";
import { BidangChip, RelevanceBadge, ScoreBar } from "./bits";

interface Props {
  r: SearchResult;
  method: Method;
  maxScore: number;
  selected: boolean;
  onSelect: () => void;
  detailHref: string;
  judging: boolean;
  judgment?: number;
  onJudge: (grade: number | undefined) => void;
}

export function ResultCard({ r, method, maxScore, selected, onSelect, detailHref, judging, judgment, onJudge }: Props) {
  const isTop = r.rank === 1 && method !== "boolean";
  return (
    <article
      aria-labelledby={`t-${r.doc_id}`}
      className={`group relative rounded-xl border bg-surface shadow-paper transition-colors ${
        selected ? "border-primary" : "border-line hover:border-ink-muted/40"
      }`}
    >
      <span
        className="absolute inset-y-3 left-0 w-1 rounded-r-full"
        style={{ background: bidangColor(r.bidang) }}
        aria-hidden
      />
      <div className="flex gap-4 p-4 pl-5 sm:p-5 sm:pl-6">
        <div className="w-10 shrink-0 pt-0.5 text-center">
          {isTop ? (
            <span
              className="inline-grid h-10 w-10 -rotate-12 place-items-center rounded-full border-2 border-stamp font-display text-sm font-extrabold text-stamp"
              aria-label="Peringkat 1"
            >
              #1
            </span>
          ) : (
            <span className="font-display text-2xl font-bold text-ink-muted/80 tabular" aria-label={`Urutan ${r.rank}`}>
              {r.rank}
            </span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <BidangChip code={r.bidang} label={r.bidang_label} />
            <span className="font-mono text-xs text-ink-muted">{r.doc_id}</span>
            {r.tie && (
              <span
                className="rounded-full bg-surface-2 px-2 py-0.5 text-xs text-ink-muted ring-1 ring-line"
                title="Skor sama dengan dokumen di dekatnya; urutan diputus aturan tie-breaking"
              >
                Skor seri{r.tie_break ? `: ${TIE_RULE[r.tie_break]}` : ""}
              </span>
            )}
            <RelevanceBadge relevance={r.relevance} />
          </div>

          <h3 id={`t-${r.doc_id}`} className="mt-1 font-display text-lg font-semibold leading-snug">
            <Link href={detailHref} className="hover:text-primary hover:underline hover:underline-offset-4">
              {r.title}
            </Link>
          </h3>
          <p className="text-sm text-ink-muted">{r.company}</p>

          <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-muted">
            <li className="flex items-center gap-1">
              <MapPin size={13} aria-hidden /> {r.location}
            </li>
            <li className="flex items-center gap-1">
              <Briefcase size={13} aria-hidden /> {jobTypeLabel(r.job_type)}
            </li>
            <li className="flex items-center gap-1">
              <GraduationCap size={13} aria-hidden /> {educationLabel(r.education)}
            </li>
            {r.salary && (
              <li className="flex items-center gap-1">
                <Wallet size={13} aria-hidden /> {r.salary}
              </li>
            )}
            <li>{postedAgo(r.posted_at)}</li>
          </ul>

          <p
            className="mt-3 text-[0.94rem] leading-relaxed text-ink/90"
            // Snippet dari API sudah di-escape; hanya tag <mark> yang dibiarkan.
            dangerouslySetInnerHTML={{ __html: r.snippet }}
          />

          <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2">
            {r.score != null ? (
              <ScoreBar score={r.score} max={maxScore} method={method} />
            ) : (
              <span className="text-sm text-ink-muted">Tidak diperingkat (Boolean)</span>
            )}
            {r.matched_terms.length > 0 && (
              <span className="flex flex-wrap items-center gap-1 text-xs text-ink-muted">
                Cocok:
                {r.matched_terms.map((t) => (
                  <span key={t} className="stabilo font-mono text-xs">
                    {t}
                  </span>
                ))}
              </span>
            )}
            {r.term_contrib && (
              <button
                type="button"
                onClick={onSelect}
                aria-pressed={selected}
                className="ml-auto text-sm font-medium text-primary underline-offset-4 hover:underline"
              >
                {selected ? "Sedang dijelaskan" : "Kenapa peringkat ini?"}
              </button>
            )}
          </div>

          {judging && (
            <div className="mt-3 flex items-center gap-2 border-t border-dashed border-line pt-3 text-sm">
              <span className="text-ink-muted">Menurutmu lowongan ini relevan?</span>
              <button
                type="button"
                onClick={() => onJudge(judgment === 1 ? undefined : 1)}
                aria-pressed={judgment === 1}
                className={`flex items-center gap-1 rounded-md px-2.5 py-1 ring-1 transition-colors ${
                  judgment === 1 ? "bg-success text-white ring-success" : "ring-line hover:ring-success"
                }`}
              >
                <Check size={14} aria-hidden /> Relevan
              </button>
              <button
                type="button"
                onClick={() => onJudge(judgment === 0 ? undefined : 0)}
                aria-pressed={judgment === 0}
                className={`flex items-center gap-1 rounded-md px-2.5 py-1 ring-1 transition-colors ${
                  judgment === 0 ? "bg-danger text-white ring-danger" : "ring-line hover:ring-danger"
                }`}
              >
                <X size={14} aria-hidden /> Tidak
              </button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}
