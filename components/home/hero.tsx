"use client";

import { useQuery } from "@tanstack/react-query";
import { motion, useReducedMotion } from "motion/react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { SearchForm } from "@/components/search/search-form";
import { api } from "@/lib/api";
import { bidangColor } from "@/lib/bidang";
import { educationLabel, jobTypeLabel, num } from "@/lib/format";
import { buildSearchHref } from "@/lib/search-url";
import { useDebounced } from "@/lib/use-debounced";

const START = "admin gudang";

export function Hero() {
  const router = useRouter();
  const [typed, setTyped] = useState(START);
  const q = useDebounced(typed.trim(), 300);
  const reduce = useReducedMotion();

  // Demo langsung: lowongan teratas BM25 untuk apa pun yang sedang diketik.
  const preview = useQuery({
    queryKey: ["preview", q],
    queryFn: () => api.search(q, "bm25", 5),
    enabled: q.length > 1,
    placeholderData: (prev) => prev,
    retry: false,
  });
  const top = preview.data?.results[0];

  return (
    <section className="mx-auto grid max-w-6xl gap-10 px-4 pb-12 pt-10 sm:px-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] lg:items-center lg:pt-16">
      <div>
        <h1 className="font-display text-[clamp(2.4rem,5.4vw,4.25rem)] font-extrabold leading-[1.02] tracking-[-0.03em]">
          Temukan kerja pertamamu, bukan sekadar kata kunci.
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink-muted">
          400 lowongan untuk lulusan baru dan pencari magang dari 10 bidang. Setiap hasil menunjukkan kata yang cocok dan
          seberapa besar sumbangannya ke peringkat.
        </p>
        <div className="mt-8" data-help-id="home-search">
          <SearchForm
            size="hero"
            initial={{ query: START, method: "vsm", k: 10 }}
            onQueryChange={setTyped}
            onSubmit={(v) => router.push(buildSearchHref(v))}
          />
        </div>
      </div>

      <div aria-live="polite" className="relative" data-help-id="home-preview">
        <p className="mb-3 text-sm text-ink-muted">
          Teratas untuk <span className="font-semibold text-ink">&ldquo;{q || "…"}&rdquo;</span> saat kamu mengetik
        </p>
        <motion.article
          key={top?.doc_id ?? "kosong"}
          initial={reduce ? false : { opacity: 0, y: 10, rotate: -0.6 }}
          animate={{ opacity: 1, y: 0, rotate: -0.6 }}
          transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}
          className="relative rounded-xl border border-line bg-surface p-6 shadow-paper"
        >
          {/* paku tempel di papan */}
          <span className="absolute -top-2 left-1/2 h-4 w-4 -translate-x-1/2 rounded-full bg-stamp shadow-md ring-2 ring-surface" aria-hidden />
          {top ? (
            <>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="flex items-center gap-2 text-xs text-ink-muted">
                    <span className="h-2.5 w-2.5 rounded-[3px]" style={{ background: bidangColor(top.bidang) }} aria-hidden />
                    {top.bidang_label}
                  </p>
                  <h2 className="mt-1 font-display text-2xl font-bold leading-tight">{top.title}</h2>
                  <p className="text-sm text-ink-muted">
                    {top.company}, {top.location}
                  </p>
                </div>
                <span className="grid h-14 w-14 shrink-0 -rotate-12 place-items-center rounded-full border-[2.5px] border-stamp font-display text-lg font-extrabold text-stamp">
                  #1
                </span>
              </div>
              <p className="mt-4 text-[0.95rem] leading-relaxed" dangerouslySetInnerHTML={{ __html: top.snippet }} />
              <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-dashed border-line pt-4 text-sm">
                <div>
                  <dt className="text-xs text-ink-muted">Skor BM25</dt>
                  <dd className="font-mono text-base tabular">{num(top.score ?? 0, 3)}</dd>
                </div>
                <div>
                  <dt className="text-xs text-ink-muted">Tipe</dt>
                  <dd>{jobTypeLabel(top.job_type)}</dd>
                </div>
                <div>
                  <dt className="text-xs text-ink-muted">Pendidikan</dt>
                  <dd>{educationLabel(top.education)}</dd>
                </div>
              </dl>
              <p className="mt-3 text-xs text-ink-muted">
                {preview.data?.total_matches.toLocaleString("id-ID")} lowongan memuat kata ini. Kata yang distabilo adalah yang
                dihitung mesin.
              </p>
            </>
          ) : (
            <p className="py-10 text-center text-ink-muted">
              {preview.isError
                ? "Belum ada kecocokan. Coba kata lain, misalnya “kasir” atau “perawat”."
                : q.length > 1
                  ? "Mencari…"
                  : "Ketik minimal dua huruf."}
            </p>
          )}
        </motion.article>
      </div>
    </section>
  );
}
