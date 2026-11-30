"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { BIDANG, bidangColor } from "@/lib/bidang";
import { int } from "@/lib/format";
import { buildSearchHref } from "@/lib/search-url";

// Satu query contoh per bidang untuk tautan cepat.
const SAMPLE: Record<string, string> = {
  ADM: "admin kantor",
  SLS: "sales lapangan",
  MKT: "content creator",
  FIN: "staff akuntansi pajak",
  CSR: "customer service",
  FNB: "barista",
  LOG: "admin gudang",
  PRD: "operator produksi",
  KES: "perawat klinik",
  EDU: "guru les",
};

export function BidangStrip() {
  const stats = useQuery({ queryKey: ["stats"], queryFn: api.stats });
  const s = stats.data;
  return (
    <section data-help-id="home-fields" aria-labelledby="bidang" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h2 id="bidang" className="font-display text-2xl font-bold tracking-tight sm:text-3xl">
          Sepuluh bidang, masing-masing 40 lowongan
        </h2>
        {s && (
          <p className="text-sm text-ink-muted tabular">
            {int(s.vocabulary_size)} istilah unik, rata-rata {int(Math.round(s.avgdl))} istilah per lowongan
          </p>
        )}
      </div>
      <ul className="mt-6 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {BIDANG.map((b) => (
          <li key={b.code}>
            <Link
              href={buildSearchHref({ query: SAMPLE[b.code], method: "vsm", k: 10 }, { bidang: [b.code] })}
              className="group flex h-full flex-col gap-1 rounded-xl border border-line bg-surface p-4 transition-colors hover:border-[color:var(--c)]"
              style={{ ["--c" as string]: bidangColor(b.code) }}
            >
              <span className="h-1.5 w-8 rounded-full" style={{ background: bidangColor(b.code) }} aria-hidden />
              <span className="mt-2 font-semibold leading-snug">{b.label}</span>
              <span className="text-sm text-ink-muted">
                Coba &ldquo;{SAMPLE[b.code]}&rdquo;
              </span>
            </Link>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-sm text-ink-muted">
        Sumber: lowongan Glints Indonesia (75.748 baris), disaring ke lowongan untuk pengalaman 0–1 tahun atau magang, tanpa
        duplikat, lalu diambil acak dengan seed tetap.
      </p>
    </section>
  );
}
